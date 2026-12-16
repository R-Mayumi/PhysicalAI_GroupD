"""画像・VLM・通知の連携と、推論中のCtrl+Cを実機なしで検証する。"""

import asyncio
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from make_code.perception import mode1, mode2, mode3
from make_code.perception.src import perception_runtime as app
from make_code.perception.src.perception_settings import ModeSettings
from make_code.perception.src.vlm import InferenceError
from make_code.perception.src.world_state import Scene, WorldState


def call(name, arguments):
    return {"type": "function", "function": {
        "name": name, "arguments": json.dumps(arguments, ensure_ascii=False),
    }}


def warning(severity="caution"):
    return [
        call("update_world_state", {"summary": "正面に荷物がある。", "hazards": [
            {"key": "box", "severity": severity, "evidence": "正面の通路に荷物がある。"},
        ]}),
        call("speak", {"kind": "warning", "text": "正面に荷物があります。", "hazard_key": "box"}),
    ]


class SnapshotTests(unittest.IsolatedAsyncioTestCase):
    async def test_mode1_speaks_one_description_from_one_frame(self):
        infer = AsyncMock(return_value=[call("speak", {"text": "正面に扉があります。"})])
        output = AsyncMock(return_value=True)
        profile = ModeSettings(1, 0.01, 0, 20)
        self.assertEqual(await app.run_snapshot(profile, lambda: b"JPEG", infer, output), 0)
        frames = infer.await_args.args[0]
        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0].jpeg, b"JPEG")
        output.assert_awaited_once_with("正面に扉があります。")

    async def test_mode1_discards_result_that_arrives_too_late(self):
        clock = SimpleNamespace(now=1.0)

        async def infer(frames):
            clock.now += 21
            return [call("speak", {"text": "正面に扉があります。"})]

        output = AsyncMock()
        with patch.object(app, "time", SimpleNamespace(monotonic=lambda: clock.now)):
            with self.assertRaisesRegex(InferenceError, "時間が経過"):
                await app.run_snapshot(ModeSettings(1, 0.01, 0, 20), lambda: b"JPEG", infer, output)
        output.assert_not_awaited()


class MonitoringTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.world = WorldState(root / "world_state.json")
        self.journal = app.Journal(root / "logs", 2)

    async def test_modes2_and3_keep_capturing_and_inferring_during_speech(self):
        for mode, frames in ((2, 3), (3, 2)):
            with self.subTest(mode=mode):
                speaking = asyncio.Event()
                inferred_during_speech = asyncio.Event()
                captured = []
                windows = []

                def read_frame():
                    captured.append(b"JPEG")
                    return b"JPEG"

                async def infer(batch, world):
                    windows.append([frame.number for frame in batch])
                    if speaking.is_set():
                        inferred_during_speech.set()
                    return warning()

                async def output(text, expires_at):
                    speaking.set()
                    await asyncio.Event().wait()

                profile = ModeSettings(frames, 0.01, 0.01, 5)
                task = asyncio.create_task(app.run_session(
                    mode, profile, read_frame, infer, output, self.world, self.journal))
                try:
                    await asyncio.wait_for(inferred_during_speech.wait(), 2)
                finally:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                self.assertGreaterEqual(len(windows), 2)
                self.assertTrue(all(len(window) == frames for window in windows))
                self.assertGreater(windows[-1][-1], windows[0][-1])
                self.assertGreater(len(captured), frames)

    async def test_duplicate_warning_is_suppressed_and_urgent_escalation_is_sent(self):
        output = AsyncMock(return_value=True)
        speech = app.SpeechOutput(output, self.world, self.journal)
        worker = asyncio.create_task(speech.run())
        try:
            for number, severity in enumerate(("caution", "caution", "urgent", "urgent")):
                scene = Scene.model_validate_json(warning(severity)[0]["function"]["arguments"])
                self.world.update_scene(scene, f"2026-12-09T00:00:0{number}+00:00")
                speech.submit(app.Notification(app.utc_now(), "warning", "正面に荷物があります。", "box", severity),
                              app.time.monotonic() + 5)
                await asyncio.wait_for(speech.pending.join(), 1)
        finally:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
        self.assertEqual(output.await_count, 2)

    async def test_expired_and_cleared_warnings_are_not_spoken(self):
        for reason in ("expired", "cleared"):
            with self.subTest(reason=reason):
                output = AsyncMock(return_value=True)
                speech = app.SpeechOutput(output, self.world, self.journal)
                speech.submit(app.Notification(app.utc_now(), "warning", "正面に荷物があります。", "box", "caution"),
                              app.time.monotonic() + (-1 if reason == "expired" else 5))
                worker = asyncio.create_task(speech.run())
                try:
                    await asyncio.wait_for(speech.pending.join(), 1)
                finally:
                    worker.cancel()
                    await asyncio.gather(worker, return_exceptions=True)
                output.assert_not_awaited()
                entries = [json.loads(line) for line in self.journal.path.read_text().splitlines()]
                self.assertEqual(entries[-1]["status"], reason)

    async def test_bounded_monitoring_reports_failure_if_all_responses_are_invalid(self):
        infer = AsyncMock(return_value=[])
        output = AsyncMock()
        with self.assertRaisesRegex(InferenceError, "有効な結果"):
            await app.run_session(3, ModeSettings(2, 0.01, 0.01, 5), lambda: b"JPEG",
                                  infer, output, self.world, self.journal, max_inferences=2)
        self.assertEqual(infer.await_count, 2)
        self.assertIsNone(self.world.snapshot()["observed_at"])
        output.assert_not_awaited()

    async def test_bounded_monitoring_finishes_last_warning_before_exiting(self):
        output = AsyncMock(return_value=True)
        await app.run_session(2, ModeSettings(2, 0.01, 0.01, 5), lambda: b"JPEG",
                              AsyncMock(return_value=warning()), output,
                              self.world, self.journal, max_inferences=1)
        output.assert_awaited_once()
        entries = [json.loads(line) for line in self.journal.path.read_text().splitlines()]
        self.assertEqual(entries[-1]["status"], "sent")


class EntryPointTests(unittest.TestCase):
    def test_all_mode_scripts_use_aes_audio_and_load_driver_before_dds_camera(self):
        for mode, entry in ((1, mode1), (2, mode2), (3, mode3)):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "prompts").mkdir()
                (root / "prompts" / f"mode{mode}.txt").write_text("test")
                config = root / "config.yaml"
                config.write_text(
                    "speech_volume: 3\n"
                    "mode2: {frames: 3, capture_fps: 100, inference_interval_seconds: 0.01}\n"
                    "mode3: {frames: 2, capture_fps: 100, inference_interval_seconds: 0.01}\n")
                initialized = []
                requests = []

                def request(key, payload, record_cost=None):
                    requests.append(payload)
                    if record_cost is not None:
                        record_cost(Decimal("0.001"))
                    if mode == 1:
                        return [call("speak", {"text": "正面に扉があります。"})]
                    return [call("update_world_state", {"summary": "通路が見える。", "hazards": []})]

                def camera(interface):
                    initialized.append("camera")
                    return lambda: b"JPEG"

                stream = SimpleNamespace(start=AsyncMock(), close=AsyncMock())
                speech = AsyncMock(return_value=True)
                with patch.object(app, "HERE", root), \
                     patch.dict(app.os.environ, {}, clear=True), \
                     patch.object(app, "live_camera", side_effect=camera), \
                     patch.object(app, "request_tools", side_effect=request), \
                     patch.object(app.speaker, "read_env", return_value={
                         "OPENROUTER_API_KEY": "test", "UNITREE_ROBOT_IP": "192.168.123.161",
                         "UNITREE_GO2_AES_KEY": "1" * 32, "GO2_NET_IF": "eth0"}), \
                     patch.object(app.speaker, "load_webrtc_driver", side_effect=lambda: initialized.append("driver")), \
                     patch.object(app.speaker, "select_tts_engine", return_value="open_jtalk"), \
                     patch.object(app.speaker, "Go2AudioStream", return_value=stream), \
                     patch.object(app.speaker, "speak_text", speech):
                    arguments = ["--config", str(config)]
                    if mode != 1:
                        arguments += ["--max-inferences", "2"]
                    self.assertEqual(entry.main(arguments), 0)
                self.assertEqual(initialized, ["driver", "camera"])
                self.assertEqual(len(requests), 1 if mode == 1 else 2)
                expected_frames = {1: 1, 2: 3, 3: 2}[mode]
                for payload in requests:
                    images = [item for item in payload["messages"][1]["content"] if item["type"] == "image_url"]
                    self.assertEqual(len(images), expected_frames)
                self.assertEqual(speech.await_count, 1)
                self.assertEqual(speech.await_args.kwargs["aes_key"], "1" * 32)
                self.assertEqual(speech.await_args.kwargs["volume"], 3)
                if mode != 1:
                    self.assertIn("0.002米ドル", speech.await_args.args[0])
                    stream.close.assert_awaited_once()


class InterruptTests(unittest.TestCase):
    @unittest.skipIf(sys.platform == "win32", "SIGINT delivery differs on Windows")
    def test_ctrl_c_waits_for_in_flight_usage_then_announces_cost_and_closes(self):
        # SIGINTはテストランナーではなく、独立したPythonプロセスに送る。
        code = textwrap.dedent('''\
            import asyncio
            from decimal import Decimal
            import json
            import os
            from pathlib import Path
            import signal
            import tempfile
            import threading
            import time
            from types import SimpleNamespace
            from unittest.mock import AsyncMock, patch
            from make_code.perception.src import perception_runtime as app

            started = threading.Event()
            spoken = []
            def request(key, payload, record_cost):
                started.set()
                time.sleep(0.2)
                record_cost(Decimal('0.001'))
                return [{'type': 'function', 'function': {'name': 'update_world_state',
                        'arguments': json.dumps({'summary': '通路が見える。', 'hazards': []})}}]
            async def speak(text, **kwargs):
                spoken.append(text)
                return True
            def interrupt():
                if started.wait(5):
                    time.sleep(0.02)
                    os.kill(os.getpid(), signal.SIGINT)
            stream = SimpleNamespace(start=AsyncMock(), close=AsyncMock())
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'prompts').mkdir()
                (root / 'prompts/mode2.txt').write_text('test')
                (root / 'config.yaml').write_text(
                    'announce_api_cost: true\\n'
                    'mode2: {frames: 2, capture_fps: 100, inference_interval_seconds: 0.01}\\n'
                    'mode3: {frames: 2, capture_fps: 100, inference_interval_seconds: 0.01}\\n')
                with patch.object(app, 'HERE', root), \\
                     patch.object(app, 'live_camera', return_value=lambda: b'JPEG'), \\
                     patch.object(app, 'request_tools', side_effect=request), \\
                     patch.object(app.speaker, 'read_env', return_value={'OPENROUTER_API_KEY': 'test', 'UNITREE_ROBOT_IP': '192.168.123.161'}), \\
                     patch.object(app.speaker, 'webrtc_aes_key', return_value='1' * 32), \\
                     patch.object(app.speaker, 'load_webrtc_driver'), \\
                     patch.object(app.speaker, 'select_tts_engine', return_value='open_jtalk'), \\
                     patch.object(app.speaker, 'Go2AudioStream', return_value=stream), \\
                     patch.object(app.speaker, 'speak_text', side_effect=speak):
                    threading.Thread(target=interrupt, daemon=True).start()
                    result = app.main(2, [])
                print('RESULT ' + json.dumps({'code': result, 'spoken': spoken,
                                             'closed': stream.close.await_count}, ensure_ascii=False))
        ''')
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True,
                                text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(next(line.removeprefix("RESULT ") for line in result.stdout.splitlines()
                                 if line.startswith("RESULT ")))
        self.assertEqual(report["code"], 130)
        self.assertEqual(report["closed"], 1)
        self.assertEqual(len(report["spoken"]), 1)
        self.assertIn("0.001米ドル", report["spoken"][0])


if __name__ == "__main__":
    unittest.main()
