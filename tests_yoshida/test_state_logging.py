"""架空の機体状態で、姿勢分岐と記録を検証。実機番号の対応は仮定しない。"""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from test_language_action_execution import app, Clock, robot, plan
from go2_runtime_Yoshida import EventLog, StatePolicy


def document():
    states = {
        'ready': {'mode': [0], 'error_code': [0, 100], 'body_height_m': [.2, .5]},
        'down': {'mode': [0], 'error_code': [1001]},
        'raising': {'mode': [0], 'error_code': [1002]},
        'other': {'mode': [1], 'error_code': [0]},
    }
    rule = dict(allow_from=['ready'], skip_from=[], transient=[], complete=['ready'], timeout_s=1)
    actions = {name: dict(rule) for name in ['forward', 'backward', 'left', 'right', 'shake_hand', 'sit_down', 'sit']}
    actions['stand'] = dict(allow_from=['down'], skip_from=['ready'], transient=['raising'], complete=['ready'], timeout_s=1)
    return dict(verified_on_robot=True, robot_firmware='fictional-test-only', states=states, actions=actions)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        for name, replacement in [('monotonic', self.clock.monotonic), ('sleep', self.clock.sleep)]:
            patcher = patch.object(app.time, name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.bot = robot(self.clock)
        self.bot.telemetry = EventLog(self.directory.name)
        self.addCleanup(self.bot.telemetry.close)
        self.bot.policy = StatePolicy(document())
        self.code, self.mode, self.height = 0, 0, .3
        self.bot.state = lambda: dict(received=self.clock.now, position=[0,0,0], velocity=[0,0,0],
                                     yaw_speed=0, mode=self.mode, error_code=self.code, body_height=self.height)
        self.bot.guard = app.SafetyGuard([0,0,0], self.bot.policy.codes, self.bot.validate_state)

    def records(self):
        return [json.loads(line) for line in self.bot.telemetry.path.read_text().splitlines()]

    def test_already_standing_skips_standup_and_balance(self):
        self.bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertFalse(any(c[0] in ('StandUp','BalanceStand','Move') for c in self.bot.client.calls))
        self.assertTrue(any(r['event'] == 'action_skipped' for r in self.records()))

    def test_skip_returns_and_displays_japanese_feedback(self):
        import io
        from contextlib import redirect_stderr
        output = io.StringIO()
        with redirect_stderr(output):
            result = self.bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertEqual(result['status'], 'skipped')
        self.assertIn('すでに立っています', result['message'])
        self.assertIn('省略します', output.getvalue())
        self.assertTrue(any(r['event']=='action_feedback' and r['status']=='skipped' for r in self.records()))

    def test_rejection_feedback_has_reason_and_no_move(self):
        self.code = 1001
        with self.assertRaises(ValueError) as caught:
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        feedback = caught.exception.feedback
        self.assertEqual(feedback['status'], 'rejected')
        self.assertIn('その動作は許可されていません', feedback['message'])
        self.assertIn('開始できません', feedback['message'])
        self.assertFalse(any(c[0]=='Move' for c in self.bot.client.calls))

    def test_real_result_does_not_claim_skipped_command_was_sent(self):
        from types import SimpleNamespace
        self.bot.close = lambda: None
        args = SimpleNamespace(sdk_path=None, net_if='test', allow_state_code=1002)
        with patch.object(app,'Robot',return_value=self.bot), patch.object(app,'prepare_sdk'), patch.object(app,'network_interface',return_value='test'):
            result = app.execute_real(plan('立ち上がって'), args)
        self.assertEqual(result['status'], 'actions_skipped')
        self.assertEqual(result['events'][0]['event'], 'action_skipped')
        self.assertEqual(result['feedback'][0]['status'], 'skipped')
        self.assertIn('省略', result['note'])

    def test_down_cannot_move_or_automatically_stand(self):
        self.code = 1001
        with self.assertRaisesRegex(ValueError, '開始できません'):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(self.bot.client.calls, [('StopMove',)])

    def test_missing_policy_blocks_motion_but_stop_is_sent(self):
        self.bot.policy = None
        with self.assertRaisesRegex(app.SafetyError, '未設定'):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(self.bot.client.calls, [('StopMove',)])

    def test_ready_moves_without_posture_command_and_logs_all_sends(self):
        self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertTrue(any(c[0] == 'Move' for c in self.bot.client.calls))
        self.assertFalse(any(c[0] in ('StandUp','BalanceStand') for c in self.bot.client.calls))
        sends = [r for r in self.records() if r['event'] == 'command_send']
        results = [r for r in self.records() if r['event'] == 'command_result']
        self.assertEqual(len(sends), len(self.bot.client.calls))
        self.assertEqual(len(sends), len(results))
        self.assertTrue(all('utc' in r and 'elapsed_s' in r and 'state' in r for r in sends))

    def test_stand_waits_for_fresh_target_frames(self):
        self.code = 1001
        original = self.bot.client.StandUp
        def StandUp():
            result = original()
            self.code = 1002
            return result
        self.bot.client.StandUp = StandUp
        sleep = self.clock.sleep
        def tick(seconds):
            sleep(seconds)
            if self.clock.now > .5:
                self.code = 0
        with patch.object(app.time, 'sleep', tick):
            self.bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertEqual(sum(c[0] == 'StandUp' for c in self.bot.client.calls), 1)
        self.assertGreaterEqual(self.clock.now, .8)

    def test_target_timeout_does_not_execute_next_action(self):
        self.code = 1001
        with self.assertRaisesRegex(app.SafetyError, '完了状態'):
            self.bot.execute_action(plan('立ち上がって')['actions'][0])
        self.assertFalse(any(c[0] == 'Move' for c in self.bot.client.calls))
        self.assertIsNone(self.bot.policy.active)

    def test_known_number_with_unknown_mode_blocks(self):
        self.mode = 99
        with self.assertRaises(app.SafetyError):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(self.bot.client.calls, [('StopMove',)])
        self.assertTrue(self.bot.guard.tripped)

    def test_low_body_height_does_not_count_as_ready(self):
        self.height = .05
        with self.assertRaises(app.SafetyError):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertFalse(any(c[0] == 'Move' for c in self.bot.client.calls))

    def test_unexpected_transition_stops_before_another_move(self):
        original = self.bot.client.Move
        def Move(*args):
            result = original(*args)
            self.mode = 1  # 既知だが、このactionでは許可していない状態
            return result
        self.bot.client.Move = Move
        with self.assertRaises(app.SafetyError):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(sum(c[0] == 'Move' for c in self.bot.client.calls), 1)
        self.assertEqual(self.bot.client.calls[-1], ('StopMove',))

    def test_api_error_recorded_as_response_not_state(self):
        def Move(*args): return 4201
        self.bot.client.Move = Move
        with self.assertRaisesRegex(RuntimeError, '4201'):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        record = next(r for r in self.records() if r['event'] == 'command_result' and r['method'] == 'Move')
        self.assertEqual(record['return_code'], 4201)
        self.assertEqual(record['state']['error_code'], 0)

    def test_logging_failure_cannot_block_stop(self):
        self.bot.telemetry.failed = OSError('disk full')
        self.bot.stop()
        self.assertEqual(self.bot.client.calls, [('StopMove',)])
        with self.assertRaises(app.SafetyError):
            self.bot.guard.check(self.bot.state(), self.clock.now)

    def test_stop_action_still_sends_when_logging_fails(self):
        self.bot.telemetry.failed = OSError('disk full')
        with self.assertRaises(app.SafetyError):
            self.bot.execute_action(plan('止まって')['actions'][0])
        self.assertEqual(self.bot.client.calls, [('StopMove',)])

    def test_wrong_sdk_method_cannot_be_sent_for_action(self):
        self.bot.policy.begin('forward', self.bot.state())
        with self.assertRaisesRegex(app.SafetyError, '対応しない'):
            self.bot.request(self.bot.client.StandUp)
        self.assertFalse(self.bot.client.calls)

    def test_transient_state_cannot_send_move(self):
        self.bot.policy.actions['forward']['transient'] = ['raising']
        self.bot.policy.begin('forward', self.bot.state())
        self.code = 1002
        with self.assertRaisesRegex(app.SafetyError, '遷移途中'):
            self.bot.request(self.bot.client.Move, .1, 0, 0)
        self.assertFalse(self.bot.client.calls)

    def test_state_change_records_both_topics_and_repeated_sample(self):
        state = self.bot.state()
        for topic in ['rt/sportmodestate','rt/lf/sportmodestate']:
            self.bot.telemetry.state(topic, state)
            self.bot.telemetry.state(topic, state)
        self.code = 100
        self.bot.telemetry.state('rt/sportmodestate', self.bot.state())
        self.clock.sleep(1.1)
        self.bot.telemetry.state('rt/sportmodestate', self.bot.state())
        events = [r for r in self.records() if r['event'].startswith('state_')]
        self.assertEqual([r['event'] for r in events], ['state_change']*3 + ['state_sample'])

    def test_same_old_frame_cannot_confirm_completion(self):
        state = self.bot.state()
        self.bot.state = lambda: state
        with self.assertRaises(app.SafetyError):
            self.bot.confirm_action_state(self.bot.policy.actions['forward'])
        self.assertTrue(self.bot.guard.tripped)

    def test_sdk_exception_recorded_and_stop_requested(self):
        def Move(*args): raise OSError('transport lost')
        self.bot.client.Move = Move
        with self.assertRaisesRegex(OSError, 'transport lost'):
            self.bot.execute_action(plan('前に進んで')['actions'][0])
        self.assertEqual(self.bot.client.calls[-1], ('StopMove',))
        self.assertTrue(any(r['event']=='command_exception' for r in self.records()))

    def test_unverified_template_cannot_enable_motion(self):
        data = document(); data['verified_on_robot'] = False
        with self.assertRaisesRegex(ValueError, '実機照合'):
            StatePolicy(data)

    def test_ambiguous_mapping_rejected(self):
        data = document(); data['states']['duplicate'] = data['states']['ready']
        policy = StatePolicy(data)
        with self.assertRaisesRegex(ValueError, '一意'):
            policy.classify(self.bot.state())

    def test_concurrent_log_records_have_unique_ordered_sequence(self):
        workers = [threading.Thread(target=lambda: [self.bot.log_event('test') for _ in range(20)]) for _ in range(4)]
        for worker in workers: worker.start()
        for worker in workers: worker.join()
        sequence = [r['sequence'] for r in self.records()]
        self.assertEqual(sequence, list(range(1,82)))


class ObservationTests(unittest.TestCase):
    def test_read_only_receives_unknown_codes_without_any_motion(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import Mock
        message = SimpleNamespace(position=[0,0,0], velocity=[0,0,0], yaw_speed=0,
                                  mode=99, error_code=90005, body_height=.31, progress=.5, gait_type=4)
        client = Mock()
        client.GetServerApiVersion.return_value = (0, 'test')
        subscribers = []
        def subscriber(topic, kind):
            sub = SimpleNamespace(Init=lambda callback, size: callback(message), Close=Mock())
            subscribers.append(sub)
            return sub
        modules = {
            'unitree_sdk2py.core.channel': SimpleNamespace(ChannelFactoryInitialize=Mock(), ChannelSubscriber=subscriber),
            'unitree_sdk2py.idl.unitree_go.msg.dds_': SimpleNamespace(SportModeState_=object),
            'unitree_sdk2py.go2.sport.sport_client': SimpleNamespace(SportClient=lambda: client),
        }
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, modules), patch.object(app.time, 'sleep'):
            bot = app.Robot('fake', monitor_enabled=False, observe_only=True, log_dir=directory)
            self.assertEqual(bot.state()['error_code'],90005)
            path = bot.telemetry.path
            bot.close()
            records = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(sum(r['event']=='state_change' for r in records),2)
            self.assertTrue(all(r['state']['body_height']==.31 for r in records if r['event']=='state_change'))
            for method in ['StandUp','BalanceStand','Move','StopMove','Sit','Hello']:
                getattr(client, method).assert_not_called()
            self.assertTrue(all(sub.Close.call_count==1 for sub in subscribers))
