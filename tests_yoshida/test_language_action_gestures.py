"""お手・お座りのSDK呼出しと安全処理。実機・実モデルは使用しない。"""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_language_action_execution import app, Clock, robot, plan


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.mono = patch.object(app.time, 'monotonic', self.clock.monotonic)
        self.sleep = patch.object(app.time, 'sleep', self.clock.sleep)
        self.mono.start()
        self.sleep.start()
        self.addCleanup(self.mono.stop)
        self.addCleanup(self.sleep.stop)

    def test_japanese_aliases_keep_sit_separate_from_lying_down(self):
        for text, name in [('お手','shake_hand'), ('おてして','shake_hand'), ('握手して','shake_hand'),
                           ('お座り','sit_down'), ('おすわりして','sit_down'), ('座って','sit_down'),
                           ('伏せて','sit'), ('ふせ','sit')]:
            with self.subTest(text=text):
                self.assertEqual(plan(text)['actions'][0]['action'], name)
                self.assertEqual(plan(text)['actions'][0]['params'], {})

    def test_gestures_reject_mixed_actions_and_extra_parameters(self):
        for name in ('sit_down', 'shake_hand'):
            for actions in ([app.raw_action(name),app.raw_action('forward')],
                            [app.raw_action(name),app.raw_action('wait')],
                            [{'action':name,'params':{'duration_s':1}}]):
                with self.assertRaises(app.CommandError):
                    app.validate_plan(app.envelope(actions))
        for text in ('おかわり', '右手でお手', '2回お手', 'お手しないで'):
            with self.assertRaises(app.CommandError):
                app.parse_rule(text)

    def test_exact_sdk_methods_once_without_move_or_automatic_stand(self):
        for text, method in [('お手','Hello'),('お座り','Sit')]:
            bot = robot(self.clock)
            bot.execute_action(plan(text)['actions'][0])
            self.assertEqual(bot.client.calls.count((method,)), 1)
            self.assertEqual(bot.client.calls[0], ('StopMove',))
            self.assertEqual(bot.client.calls[-1], (method,) if method == 'Sit' else ('StopMove',))
            self.assertFalse(any(c[0] in ('Move','StandUp','BalanceStand','StandDown') for c in bot.client.calls))
            self.assertGreaterEqual(self.clock.now, app.GESTURE_OBSERVATION_SECONDS)

    def test_nonzero_api_response_fails_and_requests_stop(self):
        for text, method_name in [('お手','Hello'),('お座り','Sit')]:
            bot = robot(self.clock)
            def failing():
                bot.client.calls.append((method_name,))
                return 4201
            failing.__name__ = method_name
            setattr(bot.client, method_name, failing)
            with self.assertRaises(RuntimeError):
                bot.execute_action(plan(text)['actions'][0])
            self.assertEqual(bot.client.calls[-1], ('StopMove',))

    def test_guard_blocks_gesture_after_trip(self):
        for method_name in ('Hello','Sit'):
            bot = robot(self.clock)
            bot.guard.tripped = True
            with self.assertRaises(app.SafetyError):
                bot.request(getattr(bot.client, method_name))
            self.assertEqual(bot.client.calls, [])

    def test_lost_state_during_gesture_aborts_and_stops(self):
        bot = robot(self.clock)
        original = bot.client.Hello
        def Hello():
            result = original()
            now = self.clock.now
            bot.state = lambda: {'received':now,'position':[0,0,0], 'velocity':[0,0,0],
                                 'yaw_speed':0,'error_code':0,'mode':0}
            return result
        bot.client.Hello = Hello
        with self.assertRaises(app.SafetyError):
            bot.execute_action(plan('お手')['actions'][0])
        self.assertEqual(bot.client.calls[-1], ('StopMove',))
        self.assertTrue(bot.guard.tripped)

    def test_missing_sdk_method_never_substitutes_another_action(self):
        bot = robot(self.clock)
        bot.client.Hello = None
        with self.assertRaisesRegex(app.CommandError,'Hello'):
            bot.execute_action(plan('お手')['actions'][0])
        self.assertTrue(all(c[0]=='StopMove' for c in bot.client.calls))

    def test_real_result_does_not_claim_gesture_completion(self):
        for text in ('お手','お座り'):
            bot = robot(self.clock)
            bot.close = lambda: None
            args = SimpleNamespace(sdk_path=None, net_if='test', allow_state_code=100)
            with patch.object(app,'Robot',return_value=bot), patch.object(app,'prepare_sdk'), \
                 patch.object(app,'network_interface',return_value='test'):
                result = app.execute_real(plan(text),args)
            self.assertEqual(result['status'],'sdk_gesture_request_accepted')
            self.assertFalse(result['gesture_completion_verified'])


if __name__ == '__main__':
    unittest.main()
