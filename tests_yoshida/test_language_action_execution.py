import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT/'go2_voice_Yoshida.py'
spec = importlib.util.spec_from_file_location('real_share', FILE)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class Clock:
    def __init__(self): self.now = 0.0
    def monotonic(self): return self.now
    def sleep(self, seconds): self.now += seconds


class Client:
    def __init__(self): self.calls = []
    def Move(self, *args): self.calls.append(('Move', *args)); return 0
    def BalanceStand(self): self.calls.append(('BalanceStand',)); return 0
    def StopMove(self): self.calls.append(('StopMove',)); return 0
    def StandUp(self): self.calls.append(('StandUp',)); return 0
    def StandDown(self): self.calls.append(('StandDown',)); return 0


def robot(clock, moving=False, stale=False):
    bot = app.Robot.__new__(app.Robot)
    bot.client = Client()
    bot.io_lock = threading.RLock()
    bot.guard = app.SafetyGuard([0, 0, 0])
    bot.state = lambda: {'received': 0 if stale else clock.now, 'position': [0, 0, 0],
                         'velocity': [.1 if moving else 0, 0, 0], 'yaw_speed': 0,
                         'error_code': 0}
    return bot


def plan(text='前に進んでから右に曲がって'):
    return app.validate_plan(app.parse_rule(text))


class RealTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.mono = patch.object(app.time, 'monotonic', self.clock.monotonic)
        self.sleep = patch.object(app.time, 'sleep', self.clock.sleep)
        self.mono.start(); self.sleep.start()
        self.addCleanup(self.mono.stop); self.addCleanup(self.sleep.stop)

    def test_directions_parameters_and_stop_between_actions(self):
        for name, x, yaw in [('forward', .1, 0), ('backward', -.1, 0), ('left', 0, .1), ('right', 0, -.1)]:
            with self.subTest(action=name):
                bot = robot(self.clock)
                params = {'speed_mps': .1, 'duration_s': .5} if x else {'angular_speed_rad_s': .1, 'duration_s': .5}
                action = app.validate_plan(app.envelope([app.raw_action(name, params)]))['actions'][0]
                bot.execute_action(action)
                moves = [c for c in bot.client.calls if c[0] == 'Move']
                self.assertTrue(moves)
                self.assertTrue(all(c == ('Move', x, 0.0, yaw) for c in moves))
                self.assertEqual(bot.client.calls[-1], ('StopMove',))

    def test_postures_wait_and_stop(self):
        for name, expected in [('stand', 'StandUp'), ('sit', 'StandDown'), ('wait', 'StopMove'), ('stop', 'StopMove')]:
            bot = robot(self.clock)
            action = app.validate_plan(app.envelope([app.raw_action(name)]))['actions'][0]
            bot.execute_action(action)
            self.assertIn((expected,), bot.client.calls)
            self.assertFalse(any(c[0] == 'Move' for c in bot.client.calls))

    def test_stop_timeout_does_not_advance(self):
        bot = robot(self.clock, moving=True)
        with self.assertRaises(app.SafetyError): bot.execute_action(plan()['actions'][0])
        self.assertEqual(bot.client.calls[-1], ('StopMove',))

    def test_repeated_same_state_does_not_confirm_stop(self):
        bot = robot(self.clock, stale=True)
        with self.assertRaises(app.SafetyError): bot.confirm_stopped()
        self.assertTrue(bot.guard.tripped)

    def test_no_move_after_guard_trip(self):
        bot = robot(self.clock)
        bot.guard.tripped = True
        with self.assertRaises(app.SafetyError): bot.request(bot.client.Move, .1, 0, 0)
        self.assertFalse(bot.client.calls)
        bot.stop()
        self.assertEqual(bot.client.calls, [('StopMove',)])

    def test_move_error_still_stops(self):
        bot = robot(self.clock)
        def Move(*args): return 7
        bot.client.Move = Move
        with self.assertRaises(RuntimeError): bot.execute_action(plan()['actions'][0])
        self.assertEqual(bot.client.calls[-1], ('StopMove',))

    def test_actual_range_and_total_distance_guard(self):
        bot = robot(self.clock)
        bot.guard.remaining = .01
        with self.assertRaises(app.SafetyError): bot.execute_action(plan()['actions'][0])
        self.assertFalse(any(c[0] == 'Move' for c in bot.client.calls))
        state = bot.state(); state['position'] = [.25, 0, 0]
        with self.assertRaises(app.SafetyError): bot.guard.check(state, self.clock.now)

    def test_plan_execution_order_and_cleanup(self):
        args = SimpleNamespace(sdk_path=None, net_if='eth0', allow_state_code=None)
        bot = robot(self.clock)
        bot.close = lambda: None
        with patch.object(app, 'Robot', return_value=bot), patch.object(app, 'prepare_sdk'), patch.object(app, 'network_interface', return_value='eth0'):
            result = app.execute_real(plan(), args)
        self.assertEqual([e['action'] for e in result['events']], ['forward', 'right'])
        first_turn = next(i for i,c in enumerate(bot.client.calls) if c[0] == 'Move' and c[3] < 0)
        self.assertTrue(any(c[0] == 'StopMove' for c in bot.client.calls[:first_turn]))
        self.assertTrue(result['real_robot_enabled'])

    def test_full_plan_validation_before_connect(self):
        bad = plan(); bad['actions'][1]['params']['duration_s'] = 100
        with patch.object(app, 'prepare_sdk') as sdk:
            with self.assertRaises(app.CommandError): app.execute_real(bad, SimpleNamespace())
            sdk.assert_not_called()

    def test_failure_aborts_rest_and_closes(self):
        args = SimpleNamespace(sdk_path=None, net_if='eth0', allow_state_code=None)
        from unittest.mock import Mock
        bot = Mock(); bot.execute_action.side_effect = app.SafetyError('test')
        with patch.object(app, 'Robot', return_value=bot), patch.object(app, 'prepare_sdk'), patch.object(app, 'network_interface', return_value='eth0'):
            with self.assertRaises(app.SafetyError): app.execute_real(plan(), args)
        self.assertEqual(bot.execute_action.call_count, 1)
        bot.stop.assert_called_once(); bot.close.assert_called_once()

    def test_check_connection_sends_no_motion(self):
        from unittest.mock import Mock
        bot = Mock(); bot.state.return_value = {'test': True}
        args = SimpleNamespace(sdk_path=None, net_if='eth0', allow_state_code=None)
        with patch.object(app, 'Robot', return_value=bot) as factory, patch.object(app, 'prepare_sdk'), patch.object(app, 'network_interface', return_value='eth0'):
            self.assertFalse(app.check_connection(args)['motion_commands_sent'])
        self.assertFalse(factory.call_args.kwargs['monitor_enabled'])
        bot.stop.assert_not_called(); bot.execute_action.assert_not_called(); bot.close.assert_called_once()

    def test_cli_mock_and_plan_without_sdk(self):
        for mode in ['plan', 'mock']:
            result = subprocess.run([sys.executable, str(FILE), '--text', '前に進んでから右に曲がって', '--mode', mode], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertFalse(output['real_robot_enabled'])
            self.assertEqual(output['program_version'], '0.3.0')

    def test_interrupt_stops_and_closes(self):
        from unittest.mock import Mock
        bot = Mock(); bot.execute_action.side_effect = KeyboardInterrupt
        args = SimpleNamespace(sdk_path=None, net_if='eth0', allow_state_code=None)
        with patch.object(app, 'Robot', return_value=bot), patch.object(app, 'prepare_sdk'), patch.object(app, 'network_interface', return_value='eth0'):
            with self.assertRaises(KeyboardInterrupt): app.execute_real(plan(), args)
        bot.stop.assert_called_once(); bot.close.assert_called_once()

    def test_network_selection(self):
        info = [{'ifname': 'eth0', 'addr_info': [{'family': 'inet', 'local': '192.168.123.10'}]}]
        with patch.object(app.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=json.dumps(info))):
            self.assertEqual(app.network_interface(None), 'eth0')
            self.assertEqual(app.network_interface('eth0'), 'eth0')
            with self.assertRaises(RuntimeError): app.network_interface('wrong')

    def test_cli_real_dispatch(self):
        with patch.object(app, 'execute_real', side_effect=lambda p, a: {**p, 'backend': 'unitree_sdk2', 'real_robot_enabled': True}) as run, patch.object(sys, 'stdout', new_callable=io.StringIO) as output:
            self.assertEqual(app.main(['--text', '前に進んで', '--mode', 'real', '--net-if', 'eth0']), 0)
            self.assertTrue(json.loads(output.getvalue())['real_robot_enabled'])
            self.assertEqual(run.call_args.args[1].net_if, 'eth0')

    def test_cli_check_dispatch(self):
        with patch.object(app, 'check_connection', return_value={'status': 'connected'}) as check, patch.object(sys, 'stdout', new_callable=io.StringIO) as output:
            self.assertEqual(app.main(['--check', '--net-if', 'eth0']), 0)
            self.assertEqual(json.loads(output.getvalue())['status'], 'connected')
            check.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
