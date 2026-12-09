"""時間ベースのUWB通知判定を、機体・ネットワーク・音声なしで確認する。"""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import go2_owner_call as app


class SeparationTests(unittest.TestCase):
    def setUp(self):
        self.separation = app.Separation(3.0, 2.0, 5.0)

    def fill(self, begin, end, step=0.25):
        for index in range(round((end - begin) / step) + 1):
            self.separation.observe(begin + index * step, 4.0, 0)

    def test_no_data_never_alerts(self):
        self.assertFalse(self.separation.take_alert(100))

    def test_five_seconds_then_one_alert(self):
        self.fill(0, 4.75)
        self.assertFalse(self.separation.take_alert(4.75))
        self.separation.observe(5, 4, 0)
        self.assertTrue(self.separation.take_alert(5))
        self.assertFalse(self.separation.take_alert(5.1))

    def test_exactly_half_missing_is_allowed_without_resetting_on_gaps(self):
        for second in range(6):
            self.separation.observe(second, 4, 0)
        self.assertAlmostEqual(self.separation.missing_ratio(5), 0.5)
        self.assertEqual(self.separation.far_since, 0)
        self.assertTrue(self.separation.take_alert(5))

    def test_more_than_half_missing_rejects_even_with_many_samples(self):
        for index in range(200):
            self.separation.observe(index / 100, 4, 0)
        self.separation.observe(5, 4, 0)
        self.assertGreater(self.separation.missing_ratio(5), 0.5)
        self.assertFalse(self.separation.take_alert(5))

    def test_stale_last_distance_does_not_alert(self):
        self.fill(0, 4)
        self.assertFalse(self.separation.take_alert(5))
        self.separation.observe(5, 4, 0)
        self.assertTrue(self.separation.take_alert(5))

    def test_only_recent_window_counts_after_long_outage(self):
        self.fill(0, 10)
        self.separation.observe(15, 4, 0)
        self.assertFalse(self.separation.take_alert(15))
        self.fill(15.5, 17.5, 0.5)
        self.assertAlmostEqual(self.separation.missing_ratio(17.5), 0.5)
        self.assertTrue(self.separation.take_alert(17.5))

    def test_in_range_observation_requires_a_new_five_second_window(self):
        self.fill(0, 4.75)
        self.separation.observe(5, 2.5, 0)
        self.fill(5.25, 10)
        self.assertFalse(self.separation.take_alert(10))
        self.separation.observe(10.25, 4, 0)
        self.assertTrue(self.separation.take_alert(10.25))

    def test_rearming_requires_two_meters_or_less(self):
        self.fill(0, 5)
        self.assertTrue(self.separation.take_alert(5))
        self.separation.observe(6, 2.5, 0)
        self.fill(7, 12)
        self.assertFalse(self.separation.take_alert(12))
        self.separation.observe(13, 2, 0)
        self.fill(14, 19)
        self.assertTrue(self.separation.take_alert(19))

    def test_invalid_distance_or_error_resets_the_window(self):
        for distance, error in ((0, 0), (-1, 0), (float('nan'), 0),
                                (float('inf'), 0), (4, 1)):
            with self.subTest(distance=distance, error=error):
                self.separation = app.Separation(3, 2, 5)
                self.fill(0, 4.75)
                self.separation.observe(5, distance, error)
                self.assertIsNone(self.separation.far_since)
                self.assertFalse(self.separation.take_alert(5))
                self.fill(6, 11)
                self.assertTrue(self.separation.take_alert(11))

    def test_zero_length_window_retains_explicit_immediate_mode(self):
        separation = app.Separation(3, 2, 0)
        separation.observe(0, 4, 0)
        self.assertTrue(separation.take_alert(0))

    def test_cli_uses_five_second_default(self):
        captured = []

        async def run(args):
            captured.append(args)

        with patch.object(app, 'run_monitor', run):
            self.assertEqual(app.main(['--net-if', 'test', '--dry-run']), 0)
        self.assertEqual(captured[0].hold_s, 5)


class PlaybackTests(unittest.IsolatedAsyncioTestCase):
    async def test_audio_rechecks_recent_missing_ratio_after_delay(self):
        clock = SimpleNamespace(now=0.0)
        sample = SimpleNamespace(distance_est=4.0, error_state=0)
        finished = asyncio.Event()

        class Subscriber:
            closed = False

            def Init(self, callback):
                self.callback = callback
                for index in range(21):
                    clock.now = index * 0.25
                    callback(sample)

            def Close(self):
                self.closed = True

        subscriber = Subscriber()
        checked = []

        async def play(still_far):
            checked.append(still_far())
            clock.now = 10
            subscriber.callback(sample)
            checked.append(still_far())
            finished.set()

        args = SimpleNamespace(far_m=3, near_m=2, hold_s=5, check=False)
        with patch.object(app, 'time', SimpleNamespace(monotonic=lambda: clock.now)):
            task = asyncio.create_task(app.monitor(subscriber, args, play, report=lambda message: None))
            try:
                await asyncio.wait_for(finished.wait(), 1)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(checked, [True, False])
        self.assertTrue(subscriber.closed)


if __name__ == '__main__':
    unittest.main()
