"""mcfの内蔵ルールと姿勢保持を、実機への送信なしで検査する。"""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from go2_runtime_Yoshida import EventLog, StatePolicy
from test_language_action_execution import app, Clock, robot, plan
from test_state_logging import document


class McfActionTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        for name, replacement in [('monotonic',self.clock.monotonic), ('sleep',self.clock.sleep)]:
            patcher = patch.object(app.time, name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.bot = robot(self.clock)
        self.bot.telemetry = EventLog(self.directory.name)
        self.addCleanup(self.bot.telemetry.close)
        self.bot.policy = StatePolicy.for_controller('mcf')
        self.code = 100
        self.bot.state = lambda: dict(received=self.clock.now, position=[0,0,0], velocity=[0,0,0],
                                     yaw_speed=0, mode=0, error_code=self.code, body_height=.32)
        self.bot.guard = app.SafetyGuard([0,0,0], self.bot.policy.codes, self.bot.validate_state)
        self.timeouts = []
        self.bot.client.SetTimeout = self.timeouts.append

        def StopMove():
            self.bot.client.calls.append(('StopMove',))
            self.code = 100
            return 0
        self.bot.client.StopMove = StopMove

    def test_sit_from_observed_free_walk_is_permitted_and_kept_after_cli_finishes(self):
        def Sit():
            self.bot.client.calls.append(('Sit',))
            self.code = 1007
            return 0
        self.bot.client.Sit = Sit
        self.bot.close = lambda: None
        args = SimpleNamespace(sdk_path=None, net_if='test', allow_state_code=1002)
        with patch.object(app,'Robot',return_value=self.bot), patch.object(app,'prepare_sdk'), \
                patch.object(app,'network_interface',return_value='test'):
            result = app.execute_real(plan('お座り'), args)
        self.assertEqual(result['feedback'][0]['status'], 'completed')
        self.assertEqual(self.bot.client.calls, [('StopMove',), ('Sit',)])
        self.assertEqual(self.code, 1007)
        self.assertEqual(self.timeouts, [7.0, 1.0])

    def test_repeated_sit_skips_sdk_command(self):
        self.code = 1007
        result = self.bot.execute_action(plan('お座り')['actions'][0])
        self.assertEqual(result['status'], 'skipped')
        self.assertEqual(self.bot.client.calls, [])

    def test_stand_from_sitting_uses_rise_sit_and_keeps_standing(self):
        self.code = 1007
        def RiseSit():
            self.bot.client.calls.append(('RiseSit',))
            self.code = 1002
            return 0
        self.bot.client.RiseSit = RiseSit
        result = self.bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(self.bot.client.calls, [('RiseSit',)])
        self.assertEqual(self.code, 1002)

    def test_move_accepts_moving_marker_and_stops_afterward(self):
        def Move(*args):
            self.bot.client.calls.append(('Move',*args))
            self.code = 1005
            return 0
        self.bot.client.Move = Move
        result = self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(result['status'], 'completed')
        self.assertTrue(any(call[0]=='Move' for call in self.bot.client.calls))
        self.assertEqual(self.bot.client.calls[-1], ('StopMove',))
        self.assertEqual(self.code, 100)
        self.assertAlmostEqual(self.bot.guard.remaining, .10)

    def test_unknown_controller_has_no_automatic_motion_policy(self):
        self.assertIsNone(StatePolicy.for_controller('unknown'))

    def test_locked_standing_prepares_walk_before_move_without_standup(self):
        self.code = 1002
        def Move(*args):
            self.assertIn(self.code, (100, 1005))
            self.bot.client.calls.append(('Move',*args))
            self.code = 1005
            return 0
        self.bot.client.Move = Move
        result = self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(self.bot.client.calls[0], ('StopMove',))
        self.assertTrue(any(call[0]=='Move' for call in self.bot.client.calls))
        self.assertFalse(any(call[0] in ('StandUp','RiseSit') for call in self.bot.client.calls))

    def test_locked_standing_cannot_send_move_before_preparation(self):
        self.code = 1002
        self.bot.policy.begin('forward', self.bot.state())
        with self.assertRaisesRegex(app.SafetyError, '遷移途中'):
            self.bot.request(self.bot.client.Move, .1, 0, 0)
        self.assertEqual(self.bot.client.calls, [])

    def test_down_or_unsupported_mode_cannot_move(self):
        for code in (1001, 1004, 1007, 2011, 9999):
            with self.subTest(code=code):
                self.code = code
                self.bot.guard.tripped = False
                self.bot.client.calls.clear()
                with self.assertRaises((app.SafetyError, ValueError)):
                    self.bot.execute_action(plan('前に進んで')['actions'][0])
                self.assertFalse(any(call[0]=='Move' for call in self.bot.client.calls))
                self.assertEqual(self.bot.client.calls[-1], ('StopMove',))

    def test_sdk_refusal_still_stops_and_restores_timeout(self):
        def Sit():
            self.bot.client.calls.append(('Sit',))
            return 4201
        self.bot.client.Sit = Sit
        with self.assertRaisesRegex(RuntimeError, '4201'):
            self.bot.execute_action(plan('お座り')['actions'][0])
        self.assertEqual(self.bot.client.calls[-1], ('StopMove',))
        self.assertEqual(self.timeouts, [7.0, 1.0])

    def test_unknown_numeric_state_still_latches_stop(self):
        self.code = 9999
        with self.assertRaises(app.SafetyError):
            self.bot.guard.check(self.bot.state(), self.clock.now)
        self.code = 100
        with self.assertRaises(app.SafetyError):
            self.bot.guard.check(self.bot.state(), self.clock.now)


class AutomaticPolicyTests(unittest.TestCase):
    def test_identified_mcf_selects_builtin_without_sending_motion(self):
        sample = SimpleNamespace(position=[0,0,0], velocity=[0,0,0], yaw_speed=0,
                                 mode=0, error_code=100, body_height=.32)
        client = Mock()
        client.GetServerApiVersion.return_value = (0, '1.0.0.1')
        switcher = Mock()
        switcher.CheckMode.return_value = (0, {'name':'mcf'})
        modules = {
            'unitree_sdk2py.core.channel': SimpleNamespace(ChannelFactoryInitialize=Mock(),
                ChannelSubscriber=lambda *args: SimpleNamespace(
                    Init=lambda callback,size: callback(sample), Close=Mock())),
            'unitree_sdk2py.idl.unitree_go.msg.dds_': SimpleNamespace(SportModeState_=object),
            'unitree_sdk2py.go2.sport.sport_client': SimpleNamespace(SportClient=lambda:client),
            'unitree_sdk2py.comm.motion_switcher.motion_switcher_client': SimpleNamespace(
                MotionSwitcherClient=lambda:switcher),
        }
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, modules), \
                patch.object(app.time, 'sleep'):
            bot = app.Robot('test', monitor_enabled=False, log_dir=directory)
            self.assertEqual(bot.policy.source, 'builtin_mcf')
            self.assertEqual(bot.policy.begin('sit_down', bot.state()), ('allow','ready'))
            bot.close()
            policy_file = Path(directory)/'custom.json'
            policy_file.write_text(json.dumps(document()))
            switcher.CheckMode.reset_mock()
            bot = app.Robot('test', monitor_enabled=False, state_policy=policy_file, log_dir=directory)
            self.assertEqual(bot.policy.source, 'custom_state_policy')
            switcher.CheckMode.assert_not_called()
            bot.close()
        for method in ('Move','StandUp','StandDown','Sit','Hello','StopMove'):
            getattr(client, method).assert_not_called()
