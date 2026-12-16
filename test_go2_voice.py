from contextlib import contextmanager
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

import go2_voice as app


class SafetyTests(unittest.TestCase):
    def state(self, code=0):
        return dict(received=10.0, position=[0.0, 0.0, 0.0],
                    velocity=[0.0, 0.0, 0.0], yaw_speed=0.0, error_code=code)

    def test_default_rejects_100(self):
        with self.assertRaises(app.SafetyError):
            app.SafetyGuard([0, 0]).check(self.state(100), 10.0)

    def test_explicit_100_accepts_only_fixed_code_and_latches(self):
        for changed in (0, 101, 1013, 2010):
            with self.subTest(changed=changed):
                guard = app.SafetyGuard([0, 0], expected_error_code=100)
                self.assertEqual(guard.check(self.state(100), 10.0), 0)
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(changed), 10.0)
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(100), 10.0)

    def test_100_keeps_freshness_range_and_numeric_checks(self):
        for problem in ("stale", "range", "nan"):
            with self.subTest(problem=problem):
                state = self.state(100)
                if problem == "stale":
                    state["received"] = 9.0
                elif problem == "range":
                    state["position"][0] = app.SAFE_RANGE_M
                else:
                    state["velocity"][0] = float("nan")
                with self.assertRaises(app.SafetyError):
                    app.SafetyGuard([0, 0], expected_error_code=100).check(state, 10.0)

    def test_translation_budget_is_unchanged(self):
        guard = app.SafetyGuard([0, 0], expected_error_code=100)
        distance = sum(guard.reserve_translation() * app.LINEAR_SPEED for _ in range(2))
        self.assertAlmostEqual(distance, app.SAFE_RANGE_M)
        with self.assertRaises(app.SafetyError):
            guard.reserve_translation()

    def test_mcf_accepts_basic_motion_transitions(self):
        guard = app.SafetyGuard([0, 0], allowed_state_codes=app.MCF_BASIC_MODES)
        # 階段歩行モードで起動し、起立・歩行・停止・伏せの順に状態が変わる。
        for code in (2010, 1002, 1013, 1005, 100, 2006, 1004, 1001, 0):
            with self.subTest(code=code):
                self.assertEqual(guard.check(self.state(code), 10.0), 0)

    def test_mcf_rejects_unknown_and_unsupported_modes_and_latches(self):
        for code in (9999, 2009, 2011):  # 未知値、跳躍、倒立
            with self.subTest(code=code):
                guard = app.SafetyGuard([0, 0], allowed_state_codes=app.MCF_BASIC_MODES)
                guard.check(self.state(2010), 10.0)
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(code), 10.0)
                with self.assertRaises(app.SafetyError):
                    guard.check(self.state(2010), 10.0)

    def test_mcf_keeps_freshness_range_numeric_and_budget_checks(self):
        for problem in ("stale", "range", "nan"):
            with self.subTest(problem=problem):
                state = self.state(2010)
                if problem == "stale":
                    state["received"] = 9.0
                elif problem == "range":
                    state["position"][0] = app.SAFE_RANGE_M
                else:
                    state["velocity"][0] = float("nan")
                guard = app.SafetyGuard([0, 0], allowed_state_codes=app.MCF_BASIC_MODES)
                with self.assertRaises(app.SafetyError):
                    guard.check(state, 10.0)
        guard = app.SafetyGuard([0, 0], allowed_state_codes=app.MCF_BASIC_MODES)
        distance = sum(guard.reserve_translation() * app.LINEAR_SPEED for _ in range(2))
        self.assertAlmostEqual(distance, app.SAFE_RANGE_M)
        with self.assertRaises(app.SafetyError):
            guard.reserve_translation()


@contextmanager
def simulated_sdk(state_code=2010, controller="mcf", controller_status=0, api_status=0):
    """DDS接続と取得・動作APIを置き換え、実機への送信なしで検査する。"""
    callbacks = []
    sample = SimpleNamespace(position=[0.0, 0.0, 0.0], velocity=[0.0, 0.0, 0.0],
                             mode=0, error_code=state_code, yaw_speed=0.0)

    def subscribe(callback, depth):
        callbacks.append(callback)
        callback(sample)

    def set_code(code):
        sample.error_code = code
        for callback in callbacks:
            callback(sample)
        return 0

    client = Mock()
    client.GetServerApiVersion.return_value = (api_status, "1.0.0.1")
    client.StandUp.side_effect = lambda: set_code(1002)
    client.BalanceStand.side_effect = lambda: set_code(1013)
    client.StandDown.side_effect = lambda: set_code(1004)
    client.StopMove.side_effect = lambda: set_code(100)
    switcher = Mock()
    switcher.CheckMode.return_value = (controller_status, {"name": controller})
    channel_factory = Mock()
    modules = {
        "unitree_sdk2py.core.channel": SimpleNamespace(
            ChannelFactoryInitialize=channel_factory,
            ChannelSubscriber=Mock(side_effect=lambda *args: Mock(Init=Mock(side_effect=subscribe)))),
        "unitree_sdk2py.idl.unitree_go.msg.dds_": SimpleNamespace(SportModeState_=object),
        "unitree_sdk2py.go2.sport.sport_client": SimpleNamespace(SportClient=Mock(return_value=client)),
        "unitree_sdk2py.comm.motion_switcher.motion_switcher_client": SimpleNamespace(
            MotionSwitcherClient=Mock(return_value=switcher)),
    }
    with patch.dict(sys.modules, modules), patch.object(app.time, "sleep"):
        yield SimpleNamespace(client=client, switcher=switcher, set_code=set_code,
                              channel_factory=channel_factory, sample=sample)


class RobotConnectionTests(unittest.TestCase):
    def test_mcf_check_accepts_2010_and_only_calls_read_apis(self):
        with simulated_sdk() as sdk, patch.object(app, "network_interface", return_value="eth-test"):
            self.assertEqual(app.main(["--check", "--net-if", "eth-test"]), 0)
            sdk.channel_factory.assert_called_once_with(0, "eth-test")
            self.assertEqual(sdk.client.method_calls,
                             [call.SetTimeout(1.0), call.Init(), call.GetServerApiVersion()])
            self.assertEqual(sdk.switcher.method_calls,
                             [call.SetTimeout(1.0), call.Init(), call.CheckMode()])

    def test_mcf_posture_changes_do_not_trip_state_guard(self):
        with simulated_sdk() as sdk:
            robot = app.Robot("eth-test", monitor_enabled=False)
            try:
                robot.execute("stand")
                robot.execute("sit")
                self.assertFalse(robot.guard.tripped)
                sdk.client.StandUp.assert_called_once_with()
                sdk.client.BalanceStand.assert_called_once_with()
                sdk.client.StandDown.assert_called_once_with()
                self.assertEqual(sdk.client.StopMove.call_count, 2)
                sdk.client.Move.assert_not_called()
            finally:
                robot.close()

    def test_mcf_move_and_stop_transitions_complete(self):
        with simulated_sdk() as sdk:
            robot = app.Robot("eth-test", monitor_enabled=False)
            clock = [app.time.monotonic()]

            def sleep(seconds):
                clock[0] += seconds
                sdk.set_code(sdk.sample.error_code)

            sdk.client.Move.side_effect = lambda *args: sdk.set_code(1005)
            app.time.sleep.side_effect = sleep
            try:
                with patch.object(app.time, "monotonic", side_effect=lambda: clock[0]):
                    robot.execute("forward")
                sdk.client.Move.assert_any_call(0.15, 0.0, 0.0)
                sdk.client.StopMove.assert_called_once_with()
                self.assertFalse(robot.guard.tripped)
                self.assertAlmostEqual(robot.guard.remaining, 0.10)
                self.assertEqual(robot.state()["error_code"], 100)
            finally:
                robot.close()

    def test_other_controller_accepts_only_zero(self):
        with simulated_sdk(state_code=0, controller="other"):
            robot = app.Robot("eth-test", monitor_enabled=False)
            try:
                self.assertEqual(robot.guard.allowed_state_codes, {0})
            finally:
                robot.close()
        with simulated_sdk(controller="other") as sdk:
            with self.assertRaises(app.SafetyError):
                app.Robot("eth-test", monitor_enabled=False)
            sdk.client.StopMove.assert_not_called()
            sdk.client.Move.assert_not_called()

    def test_failed_controller_check_is_not_ignored(self):
        with simulated_sdk(controller_status=3104) as sdk:
            with self.assertRaisesRegex(RuntimeError, "運動制御系.*3104"):
                app.Robot("eth-test", monitor_enabled=False)
            sdk.client.StopMove.assert_not_called()
            sdk.client.Move.assert_not_called()

    def test_invalid_controller_response_is_rejected(self):
        with simulated_sdk() as sdk:
            sdk.switcher.CheckMode.return_value = (0, {"name": None})
            with self.assertRaisesRegex(RuntimeError, "運動制御系の応答が不正"):
                app.Robot("eth-test", monitor_enabled=False)
            sdk.client.StopMove.assert_not_called()

    def test_api_return_code_2010_is_still_a_failure(self):
        with simulated_sdk(api_status=2010) as sdk:
            with self.assertRaisesRegex(RuntimeError, "運動API.*2010"):
                app.Robot("eth-test", monitor_enabled=False)
            sdk.switcher.CheckMode.assert_not_called()
            sdk.client.StopMove.assert_not_called()

    def test_explicit_100_preserves_fixed_code_behavior(self):
        with simulated_sdk(state_code=100) as sdk:
            robot = app.Robot("eth-test", monitor_enabled=False, allowed_state_code=100)
            try:
                sdk.switcher.CheckMode.assert_not_called()
                sdk.set_code(1002)
                with self.assertRaises(app.SafetyError):
                    robot.guard.check(robot.state(), app.time.monotonic())
            finally:
                robot.close()


class ConfigTests(unittest.TestCase):
    def test_env_file_and_environment_precedence(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(app, "ROOT", Path(directory)), patch.dict(os.environ, {}, clear=True):
                self.assertIsNone(app.configured_network_interface())
                (Path(directory) / ".env").write_text('# comment\nGO2_NET_IF="eth-test" # comment\n')
                self.assertEqual(app.configured_network_interface(), "eth-test")
                os.environ["GO2_NET_IF"] = "eth-env"
                self.assertEqual(app.configured_network_interface(), "eth-env")
                os.environ["GO2_NET_IF"] = ""
                self.assertIsNone(app.configured_network_interface())

    def test_cli_overrides_file_and_check_sends_no_stop(self):
        with patch.object(app, "configured_network_interface") as config, \
                patch.object(app, "network_interface", return_value="eth-cli") as interface, \
                patch.object(app, "Robot") as robot:
            self.assertEqual(app.main(["--check", "--net-if", "eth-cli", "--allow-state-code", "100"]), 0)
            config.assert_not_called()
            interface.assert_called_once_with("eth-cli")
            robot.assert_called_once_with("eth-cli", monitor_enabled=False, allowed_state_code=100)
            robot.return_value.stop.assert_not_called()
            robot.return_value.close.assert_called_once()

    def test_default_check_uses_config(self):
        with patch.object(app, "configured_network_interface", return_value="eth-file"), \
                patch.object(app, "network_interface", return_value="eth-file") as interface, \
                patch.object(app, "Robot") as robot:
            self.assertEqual(app.main(["--check"]), 0)
            interface.assert_called_once_with("eth-file")
            robot.assert_called_once_with("eth-file", monitor_enabled=False, allowed_state_code=None)

    def test_other_code_cannot_be_allowed(self):
        with patch.object(app, "Robot") as robot:
            with self.assertRaises(SystemExit) as error:
                app.main(["--check", "--allow-state-code", "1013"])
            self.assertEqual(error.exception.code, 2)
            robot.assert_not_called()


if __name__ == "__main__":
    unittest.main()
