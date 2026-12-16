"""音声入力の回帰検査。マイク・モデルのダウンロード・実機接続は不要。"""
import io
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import wave

import go2_voice_Yoshida as app

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "音声検査にはnumpyが必要")
class SpeechTests(unittest.TestCase):
    def setUp(self):
        self.stderr = patch.object(sys, "stderr", new_callable=io.StringIO)
        self.stderr.start()
        self.addCleanup(self.stderr.stop)
        self.audio = (0.05 * np.sin(2 * np.pi * 440 * np.arange(16000) / 16000)).astype(np.float32)

    def model(self, text="前に進んで"):
        model = Mock()
        model.transcribe.return_value = (iter([SimpleNamespace(text=text)]), None)
        return model

    def test_quiet_recording_loses_dc_offset_and_gain_is_bounded(self):
        result = app.prepare_speech_audio(0.3 + self.audio / 5)
        self.assertAlmostEqual(float(result.mean()), 0, places=6)
        self.assertAlmostEqual(float(np.max(np.abs(result))), 0.04, places=5)
        self.assertEqual(result.dtype, np.float32)
        self.assertTrue(result.flags.c_contiguous)

    def test_invalid_or_silent_recordings_never_reach_decoder(self):
        for audio in (np.array([]), np.zeros(16000), np.full(16000, 0.3),
                      np.array([np.nan]), np.array([np.inf]), np.zeros((2, 2))):
            with self.subTest(shape=audio.shape):
                model = self.model()
                with self.assertRaises(app.CommandError):
                    app.transcribe_speech(model, audio)
                model.transcribe.assert_not_called()

    def test_voice_to_plan_keeps_json_output_and_uses_japanese_hints(self):
        model = self.model()
        with patch.object(app, "load_whisper_model", return_value=model), \
                patch.object(app, "microphone", return_value=3), \
                patch.object(app, "record", return_value=self.audio) as record, \
                patch.object(app, "execute_real") as execute, \
                patch.object(sys, "stdout", new_callable=io.StringIO) as output:
            result = app.main(["--voice", "--countdown", "0", "--engine", "rule"])
        self.assertEqual(result, 0)
        plan = json.loads(output.getvalue())
        self.assertEqual(plan["actions"][0]["action"], "forward")
        self.assertFalse(plan["real_robot_enabled"])
        record.assert_called_once_with(5.0, 3)
        execute.assert_not_called()
        options = model.transcribe.call_args.kwargs
        self.assertEqual(options["language"], "ja")
        self.assertEqual(options["beam_size"], 5)
        self.assertIn("前に進んで", options["initial_prompt"])

    def test_unrecognized_speech_does_not_send_real_commands(self):
        # 無音判定後の空結果と、質問・否定を含む発話を動作に置き換えない。
        for text in ("", "マイニーススンデ", "前に進まないで", "前に進めますか"):
            with self.subTest(text=text), \
                    patch.object(app, "load_whisper_model", return_value=self.model(text)), \
                    patch.object(app, "microphone", return_value=3), \
                    patch.object(app, "record", return_value=self.audio), \
                    patch.object(app, "execute_real") as execute:
                self.assertEqual(app.main(["--voice", "--countdown", "0", "--mode", "real", "--engine", "rule"]), 2)
                execute.assert_not_called()

    def test_invalid_voice_options_fail_before_recording(self):
        for options in (["--beam-size", "0"], ["--beam-size", "11"],
                        ["--seconds", "nan"], ["--seconds", "11"], ["--countdown", "-1"]):
            with self.subTest(options=options), patch.object(app, "load_whisper_model") as load:
                self.assertEqual(app.main(["--voice", *options]), 2)
                load.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("scipy"), "録音周波数変換の検査にはscipyが必要")
    def test_stereo_opposite_phase_does_not_cancel_voice_and_resamples(self):
        samples = 0.2 * np.sin(2 * np.pi * 440 * np.arange(4800) / 48000)
        sd = Mock()
        sd.PortAudioError = RuntimeError
        sd.query_devices.return_value = {"name": "stereo", "default_samplerate": 48000,
                                        "max_input_channels": 2}
        sd.check_input_settings.side_effect = [RuntimeError("stereo only"), None]
        sd.rec.return_value = np.column_stack([samples, -samples]).astype(np.float32)
        with patch.dict(sys.modules, {"sounddevice": sd}), \
                patch.object(sys, "stdout", new_callable=io.StringIO):
            audio = app.record(0.1, 0)
        self.assertEqual(audio.shape, (1600,))
        self.assertGreater(float(np.sqrt(np.mean(audio ** 2))), 0.13)
        sd.stop.assert_called_once()

    def test_recording_progress_starts_after_capture_and_preserves_samples(self):
        sd = Mock()
        sd.PortAudioError = RuntimeError
        sd.query_devices.return_value = {'name':'test microphone', 'default_samplerate':16000}
        samples = np.tile(self.audio, 3).reshape(-1, 1)
        sd.rec.return_value = samples
        clock = [0.0]
        remaining = []

        def progress(seconds):
            sd.rec.assert_called_once()
            remaining.append(seconds)

        def sleep(seconds):
            clock[0] += seconds

        timer = SimpleNamespace(monotonic=lambda: clock[0], sleep=sleep)
        with patch.dict(sys.modules, {'sounddevice':sd}), patch.object(app, 'time', timer), \
                patch.object(sys, 'stdout', new_callable=io.StringIO):
            audio = app.record(3, 0, progress=progress)
        self.assertEqual(remaining, [3, 2, 1])
        np.testing.assert_array_equal(audio, samples[:, 0])
        sd.wait.assert_called_once()
        sd.stop.assert_called_once()

    def test_recording_stops_if_progress_display_fails(self):
        sd = Mock()
        sd.PortAudioError = RuntimeError
        sd.query_devices.return_value = {'name':'test microphone', 'default_samplerate':16000}
        sd.rec.return_value = self.audio.reshape(-1, 1)
        with patch.dict(sys.modules, {'sounddevice':sd}), \
                patch.object(sys, 'stdout', new_callable=io.StringIO):
            with self.assertRaisesRegex(RuntimeError, 'display failed'):
                app.record(1, 0, progress=Mock(side_effect=RuntimeError('display failed')))
        sd.stop.assert_called_once()

    def test_saved_wav_replays_through_file_input_without_microphone(self):
        try:
            from faster_whisper.audio import decode_audio
        except ImportError:
            self.skipTest("音声ファイル検査にはfaster-whisperが必要")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "voice.wav"
            app.save_recording(path, self.audio)
            with wave.open(str(path), "rb") as recording:
                self.assertEqual(recording.getnchannels(), 1)
                self.assertEqual(recording.getframerate(), 16000)
                self.assertEqual(recording.getsampwidth(), 2)
                self.assertEqual(recording.getnframes(), 16000)
            np.testing.assert_allclose(decode_audio(str(path)), self.audio, atol=0.0001)
            with patch.object(app, "load_whisper_model", return_value=self.model()), \
                    patch.object(app, "record") as record, \
                    patch.object(app, "execute_real") as execute, \
                    patch.object(sys, "stdout", new_callable=io.StringIO) as output:
                self.assertEqual(app.main(["--audio-file", str(path), "--engine", "rule"]), 0)
            self.assertEqual(json.loads(output.getvalue())["actions"][0]["action"], "forward")
            record.assert_not_called()
            execute.assert_not_called()


class ModelAndDeviceTests(unittest.TestCase):
    def setUp(self):
        self.stderr = patch.object(sys, "stderr", new_callable=io.StringIO)
        self.stderr.start()
        self.addCleanup(self.stderr.stop)

    def test_auto_prefers_project_model_without_downloading(self):
        whisper = Mock()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "physical_ai/models/faster-whisper-small"
            path.mkdir(parents=True)
            (path / "model.bin").touch()
            with patch.object(app, "ROOT", root), patch.dict(sys.modules, {"faster_whisper": whisper}), \
                    patch.dict(os.environ):
                self.assertIs(app.load_whisper_model("auto"), whisper.WhisperModel.return_value)
            whisper.WhisperModel.assert_called_once_with(
                str(path), device="cpu", compute_type="int8", local_files_only=True)

    def test_auto_falls_back_to_cached_base_and_reports_missing_model(self):
        whisper = Mock()
        model = Mock()
        whisper.WhisperModel.side_effect = [OSError("no cached small"), model]
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(app, "ROOT", Path(directory)), \
                patch.dict(sys.modules, {"faster_whisper": whisper}), patch.dict(os.environ):
            self.assertIs(app.load_whisper_model("auto"), model)
        self.assertEqual([call.args[0] for call in whisper.WhisperModel.call_args_list], ["small", "base"])
        self.assertTrue(all(call.kwargs["local_files_only"] for call in whisper.WhisperModel.call_args_list))

    def test_explicit_model_does_not_silently_fall_back(self):
        whisper = Mock()
        whisper.WhisperModel.side_effect = OSError("missing model")
        with patch.dict(sys.modules, {"faster_whisper": whisper}), patch.dict(os.environ):
            with self.assertRaises(app.CommandError):
                app.load_whisper_model("medium")
        self.assertEqual(whisper.WhisperModel.call_count, 1)

    def test_device_listing_includes_only_inputs_and_never_loads_whisper(self):
        sd = Mock()
        sd.query_devices.return_value = [
            {"name": "speaker", "max_input_channels": 0, "default_samplerate": 48000},
            {"name": "USB mic", "max_input_channels": 1, "default_samplerate": 44100}]
        with patch.dict(sys.modules, {"sounddevice": sd}), \
                patch.object(app, "load_whisper_model") as load, \
                patch.object(app, "execute_real") as execute, \
                patch.object(sys, "stdout", new_callable=io.StringIO) as output:
            self.assertEqual(app.main(["--list-devices"]), 0)
        self.assertEqual(json.loads(output.getvalue()), [
            {"index": 1, "name": "USB mic", "input_channels": 1, "sample_rate": 44100}])
        load.assert_not_called()
        execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
