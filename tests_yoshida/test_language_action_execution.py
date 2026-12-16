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
    def Sit(self): self.calls.append(('Sit',)); return 0
    def Hello(self): self.calls.append(('Hello',)); return 0


def robot(clock, moving=False, stale=False):
    bot = app.Robot.__new__(app.Robot)
    bot.client = Client()
    bot.io_lock = threading.RLock()
    bot.guard = app.SafetyGuard([0, 0, 0])
    bot.state = lambda: {'received': 0 if stale else clock.now, 'position': [0, 0, 0],
                         'velocity': [.1 if moving else 0, 0, 0], 'yaw_speed': 0,
                         'error_code': 0, 'mode': 0}
    from go2_runtime_Yoshida import StatePolicy
    # 過去の数値・送信・停止テスト用の架空の確認済み機体。実機の番号表ではない。
    rule = dict(allow_from=['test'], skip_from=[], transient=[], complete=['test'], timeout_s=1)
    bot.policy = StatePolicy(dict(verified_on_robot=True, robot_firmware='test-only',
        states={'test': {'mode': [0], 'error_code': [0,100,1001,1002]}},
        actions={name: dict(rule) for name in ['forward','backward','left','right','stand','sit','sit_down','shake_hand']}))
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

    def test_allowed_state_codes_do_not_allow_nonzero_api_results(self):
        for state_code in (100, 1001, 1002):
            with self.subTest(state_code=state_code):
                bot = robot(self.clock)
                original_state = bot.state
                bot.state = lambda: {**original_state(), 'error_code': state_code}
                bot.execute_action(plan('前に進んで')['actions'][0])
                self.assertTrue(any(call[0] == 'Move' for call in bot.client.calls))
                for code in (100, 1001, 1002, 4201, 4202):
                    with self.subTest(api_code=code):
                        def Move(*args): return code
                        with self.assertRaises(RuntimeError):
                            bot.request(Move, .1, 0, 0)

    def test_stand_runs_with_state_1001(self):
        bot = robot(self.clock)
        original_state = bot.state
        bot.state = lambda: {**original_state(), 'error_code': 1001}
        bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertEqual(bot.client.calls, [('StandUp',)])

    def test_stand_stops_if_state_changes_from_1001_to_unallowed_1003(self):
        bot = robot(self.clock)
        original_state = bot.state
        state_code = 1001
        bot.state = lambda: {**original_state(), 'error_code': state_code}
        def StandUp():
            nonlocal state_code
            bot.client.calls.append(('StandUp',))
            state_code = 1003
            return 0
        bot.client.StandUp = StandUp
        with self.assertRaises(app.SafetyError):
            bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertTrue(bot.guard.tripped)
        self.assertEqual(bot.client.calls.count(('StandUp',)), 1)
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
            result = subprocess.run([sys.executable, str(FILE), '--text', '前に進んでから右に曲がって', '--mode', mode, '--engine', 'rule'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertFalse(output['real_robot_enabled'])
            self.assertEqual(output['program_version'], '0.5.0')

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
            self.assertEqual(app.main(['--text', '前に進んで', '--mode', 'real', '--net-if', 'eth0', '--engine', 'rule']), 0)
            self.assertTrue(json.loads(output.getvalue())['real_robot_enabled'])
            self.assertEqual(run.call_args.args[1].net_if, 'eth0')
            self.assertEqual(run.call_args.args[1].allow_state_code, 1002)

    def test_cli_check_dispatch(self):
        with patch.object(app, 'check_connection', return_value={'status': 'connected'}) as check, patch.object(sys, 'stdout', new_callable=io.StringIO) as output:
            self.assertEqual(app.main(['--check', '--net-if', 'eth0', '--engine', 'rule']), 0)
            self.assertEqual(json.loads(output.getvalue())['status'], 'connected')
            check.assert_called_once()
            self.assertEqual(check.call_args.args[0].allow_state_code, 1002)


class StateCodeTests(unittest.TestCase):
    def state(self, code=0):
        return {'received': 10.0, 'position': [0.0, 0.0, 0.0],
                'velocity': [0.0, 0.0, 0.0], 'yaw_speed': 0.0, 'error_code': code}

    def test_default_accepts_zero_100_1001_and_1002_transitions(self):
        for codes in ((0, 100, 1001, 1002, 0), (1002, 1001, 100, 0, 1002), (100, 1001, 1002, 100, 0)):
            with self.subTest(codes=codes):
                guard = app.SafetyGuard([0, 0, 0])
                guard.reserve_translation()
                remaining = guard.remaining
                for code in codes:
                    self.assertEqual(guard.check(self.state(code), 10), 0)
                self.assertFalse(guard.tripped)
                self.assertEqual(guard.remaining, remaining)
                self.assertEqual(guard.origin, (0, 0))

    def test_other_codes_reject_and_latch_even_if_allowed_code_returns(self):
        for code in (1, 101, 1003, 1013, 2010, 4201):
            with self.subTest(code=code):
                guard = app.SafetyGuard([0, 0, 0])
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(code), 10)
                for restored in (0, 100, 1001, 1002):
                    with self.assertRaises(app.SafetyError):
                        guard.check(self.state(restored), 10)

    def test_stricter_policies_still_reject_codes_outside_their_allow_list(self):
        for allowed, rejected in (((0,), 100), ((0,), 1001), ((0, 100), 1001), ((0, 100, 1001), 1002)):
            with self.subTest(allowed=allowed, rejected=rejected):
                guard = app.SafetyGuard([0, 0, 0], allowed_state_codes=allowed)
                for code in allowed:
                    guard.check(self.state(code), 10)
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(rejected), 10)

    def test_invalid_allow_list_is_rejected(self):
        for codes in ((), (100,), (1001,), (0, 1003)):
            with self.subTest(codes=codes), self.assertRaises(ValueError):
                app.SafetyGuard([0, 0, 0], allowed_state_codes=codes)

    def test_freshness_distance_and_numeric_checks_apply_to_all_allowed_codes(self):
        for code in (0, 100, 1001, 1002):
            for problem in ('stale', 'range', 'nan'):
                with self.subTest(code=code, problem=problem):
                    state = self.state(code)
                    if problem == 'stale':
                        state['received'] = 9
                    elif problem == 'range':
                        state['position'][0] = app.SAFE_RANGE_M
                    else:
                        state['velocity'][0] = float('nan')
                    guard = app.SafetyGuard([0, 0, 0])
                    with self.assertRaises(app.SafetyError):
                        guard.check(state, 10)
                    self.assertTrue(guard.tripped)

    def test_cli_explicit_policy_reaches_check_and_real_execution(self):
        for code in (0, 100, 1001, 1002):
            with self.subTest(code=code), \
                    patch.object(app, 'check_connection', return_value={'status': 'connected'}) as check, \
                    patch.object(app, 'execute_real', side_effect=lambda p, a: p) as execute, \
                    patch.object(sys, 'stdout', new_callable=io.StringIO):
                self.assertEqual(app.main(['--check', '--allow-state-code', str(code)]), 0)
                self.assertEqual(check.call_args.args[0].allow_state_code, code)
                self.assertEqual(app.main(['--text', '立ち上がって', '--mode', 'real',
                                           '--allow-state-code', str(code), '--engine', 'rule']), 0)
                self.assertEqual(execute.call_args.args[1].allow_state_code, code)

    def test_cli_cannot_allow_unknown_state_codes(self):
        for code in ('1003', '1013', '2010'):
            with self.subTest(code=code), \
                    patch.object(app, 'check_connection') as check, \
                    patch.object(sys, 'stderr', new_callable=io.StringIO):
                with self.assertRaises(SystemExit) as error:
                    app.main(['--check', '--allow-state-code', code])
                self.assertEqual(error.exception.code, 2)
                check.assert_not_called()

    def test_robot_initialization_respects_each_state_code_policy_without_motion(self):
        from unittest.mock import Mock
        profiles = ((None, {0}), (0, {0}), (100, {0, 100}),
                    (1001, {0, 100, 1001}), (1002, {0, 100, 1001, 1002}),
                    ('default', {0, 100, 1001, 1002}))
        for policy, allowed in profiles:
            for code in (0, 100, 1001, 1002, 1003):
                with self.subTest(policy=policy, code=code):
                    message = SimpleNamespace(position=[0, 0, 0], velocity=[0, 0, 0],
                                              yaw_speed=0, mode=0, error_code=code)
                    client = Mock()
                    client.GetServerApiVersion.return_value = (0, 'test')
                    switcher = Mock()
                    switcher.CheckMode.return_value = (0, {'name':'legacy'})
                    def subscriber(topic, kind):
                        return SimpleNamespace(Init=lambda callback, size: callback(message), Close=Mock())
                    modules = {
                        'unitree_sdk2py.core.channel': SimpleNamespace(
                            ChannelFactoryInitialize=Mock(), ChannelSubscriber=subscriber),
                        'unitree_sdk2py.idl.unitree_go.msg.dds_': SimpleNamespace(SportModeState_=object),
                        'unitree_sdk2py.go2.sport.sport_client': SimpleNamespace(SportClient=lambda: client),
                        'unitree_sdk2py.comm.motion_switcher.motion_switcher_client': SimpleNamespace(
                            MotionSwitcherClient=lambda: switcher),
                    }
                    settings = {} if policy == 'default' else {'allowed_state_code': policy}
                    with patch.dict(sys.modules, modules), patch.object(app.time, 'sleep'), \
                            patch.object(sys, 'stdout', new_callable=io.StringIO):
                        if code in allowed:
                            bot = app.Robot('eth-test', monitor_enabled=False, **settings)
                            try:
                                self.assertEqual(bot.state()['error_code'], code)
                                self.assertEqual(bot.guard.allowed_state_codes, allowed)
                            finally:
                                bot.close()
                        else:
                            with self.assertRaises(app.SafetyError):
                                app.Robot('eth-test', monitor_enabled=False, **settings)
                    for name in ('Move', 'BalanceStand', 'StandUp', 'StandDown', 'Sit', 'Hello', 'StopMove'):
                        getattr(client, name).assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
