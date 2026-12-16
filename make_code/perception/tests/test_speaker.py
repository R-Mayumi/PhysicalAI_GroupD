"""スピーカーの送信・音量復元・設定読込を、実機へ接続せずに検査する。"""
import asyncio
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
import wave

from make_code.perception.src import dds_speaker as dds
from make_code.perception.src import go2_speaker as app


class Audio:
    def __init__(self, fail_api=None):
        self.calls = []
        self.fail_api = fail_api

    def _Call(self, api_id, parameter):
        self.calls.append((api_id, json.loads(parameter)))
        return (1 if api_id == self.fail_api else 0), '{}'


class Volume:
    def __init__(self, delayed=False):
        self.volume = self.pending = 0
        self.delayed = delayed
        self.stale = 0
        self.sets = []

    def GetVolume(self):
        if self.stale:
            self.stale -= 1
        else:
            self.volume = self.pending
        return 0, self.volume

    def SetVolume(self, value):
        self.sets.append(value)
        self.pending = value
        self.stale = int(self.delayed)
        return 0


class SpeakerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.wav = self.root / 'test.wav'
        with wave.open(str(self.wav), 'wb') as wav:
            wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            wav.writeframes(b'\x01\x00' * 16000)
        for name in ('stdout', 'stderr'):
            output = patch.object(sys, name, new_callable=io.StringIO)
            output.start()
            self.addCleanup(output.stop)

    def test_local_env_overrides_root_without_losing_root_settings(self):
        source = self.root / 'make_code/perception/src/go2_speaker.py'
        source.parent.mkdir(parents=True)
        (self.root / '.env').write_text('OPENROUTER_API_KEY=test-key\nGO2_NET_IF=root-nic\n')
        (source.parents[1] / '.env').write_text('\ufeffGO2_NET_IF=local-nic\nUNITREE_GO2_AES_KEY="${literal}"\n',
                                               encoding='utf-8')
        with patch.object(app, '__file__', str(source)):
            env = app.read_env()
        self.assertEqual(env['OPENROUTER_API_KEY'], 'test-key')
        self.assertEqual(env['GO2_NET_IF'], 'local-nic')
        self.assertEqual(env['UNITREE_GO2_AES_KEY'], '${literal}')

    def test_explicit_env_is_used_on_its_own(self):
        path = self.root / 'custom.env'
        path.write_text('GO2_NET_IF=explicit-nic\n')
        self.assertEqual(app.read_env(path), {'GO2_NET_IF': 'explicit-nic'})

    def test_existing_open_jtalk_takes_priority(self):
        voice = self.root / 'voice.htsvoice'
        voice.touch()
        with patch.object(app.shutil, 'which', return_value='/existing/open_jtalk'):
            self.assertEqual(app.select_tts_engine('auto', self.root, voice), 'open_jtalk')

    def test_local_open_jtalk_assets_are_found_without_system_install(self):
        executable = self.root / 'usr/bin/open_jtalk'
        executable.parent.mkdir(parents=True)
        executable.touch()
        dictionary = self.root / 'usr/share/dictionary'
        dictionary.mkdir(parents=True)
        (dictionary / 'sys.dic').touch()
        voice = self.root / 'usr/share/test.htsvoice'
        voice.touch()
        with patch.object(app, 'LOCAL_OPEN_JTALK', self.root), \
                patch.object(app.shutil, 'which', return_value=None):
            assets = app.open_jtalk_assets(app.DEFAULT_DICTIONARY, app.DEFAULT_VOICE)
            self.assertEqual(assets, (str(executable), dictionary, voice))
            self.assertEqual(app.select_tts_engine('auto', app.DEFAULT_DICTIONARY, app.DEFAULT_VOICE), 'open_jtalk')

    def test_explicit_dictionary_and_voice_are_not_replaced(self):
        with patch.object(app, 'LOCAL_OPEN_JTALK', self.root):
            _, dictionary, voice = app.open_jtalk_assets(self.root / 'custom-dictionary', self.root / 'custom-voice')
        self.assertEqual(dictionary, self.root / 'custom-dictionary')
        self.assertEqual(voice, self.root / 'custom-voice')

    def test_espeak_uses_separate_system_python_and_timeout(self):
        is_file = Path.is_file
        with patch.object(Path, 'is_file', lambda path: path == Path('/usr/bin/python3') or is_file(path)), \
                patch.object(app.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run:
            app.synthesize_espeak('テストです。', self.wav)
        args = run.call_args.args[0]
        self.assertTrue(args[0].endswith('python3'))
        self.assertEqual(Path(args[2]).name, 'espeak_synth.py')
        self.assertEqual(run.call_args.kwargs['timeout'], 30)
        self.assertEqual(run.call_args.kwargs['input'], 'テストです。'.encode())

    def test_truncated_wav_is_rejected_before_hardware_access(self):
        self.wav.write_bytes(self.wav.read_bytes()[:-2])
        with patch.object(dds, 'connect_clients') as connect, self.assertRaises(ValueError):
            dds.play_wav(self.wav, net_if='eth0', volume=3)
        connect.assert_not_called()

    def test_dds_streams_exact_wav_without_file_registration_and_restores_volume(self):
        audio, volume = Audio(), Volume()
        with patch.object(dds, 'connect_clients', return_value=(audio, volume)), patch.object(dds.time, 'sleep'):
            report = dds.play_wav(self.wav, net_if='eth0', volume=3)
        chunks = [param['block_content'] for api, param in audio.calls if api == 4003]
        self.assertEqual(base64.b64decode(''.join(chunks)), self.wav.read_bytes())
        self.assertEqual(audio.calls[0][0], 4001)
        self.assertEqual(audio.calls[-1][0], 4002)
        self.assertNotIn(2001, [api for api, _ in audio.calls])
        self.assertEqual(volume.sets, [3, 0])
        self.assertEqual(report['volume_after'], 0)
        self.assertEqual(report['audible_confirmation'], 'not_confirmed')

    def test_dds_waits_for_delayed_volume_application(self):
        audio, volume = Audio(), Volume(delayed=True)
        with patch.object(dds, 'connect_clients', return_value=(audio, volume)), patch.object(dds.time, 'sleep'):
            report = dds.play_wav(self.wav, net_if='eth0', volume=3)
        self.assertEqual(report['volume_after'], 0)

    def test_failed_upload_or_exit_still_restores_volume(self):
        for failed_api in (4001, 4002, 4003):
            with self.subTest(api=failed_api):
                audio, volume = Audio(failed_api), Volume()
                with patch.object(dds, 'connect_clients', return_value=(audio, volume)), \
                        patch.object(dds.time, 'sleep'), self.assertRaises(RuntimeError):
                    dds.play_wav(self.wav, net_if='eth0', volume=3)
                self.assertEqual(audio.calls[-1][0], 4002)
                self.assertEqual(volume.GetVolume(), (0, 0))


class WebRTCTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # この検査の対象は通信と終了処理。ファイル読み取りのスレッドプールは使わない。
        worker = patch.object(app.asyncio, 'to_thread', new_callable=AsyncMock)
        mocked_worker = worker.start()
        mocked_worker.side_effect = lambda function, *args, **kwargs: function(*args, **kwargs)
        self.addCleanup(worker.stop)

    def create_wav(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'test.wav'
        with wave.open(str(path), 'wb') as wav:
            wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            wav.writeframes(b'\x01\x00' * 160)
        return path

    async def test_default_audiohub_sends_wav_and_always_exits_mode(self):
        path = self.create_wav()
        stream = app.Go2AudioStream('192.168.123.161')
        self.assertEqual(stream.playback, 'audiohub')
        with patch.object(stream, 'start', new_callable=AsyncMock), \
                patch.object(stream, '_audiohub_request', new_callable=AsyncMock) as request, \
                patch.object(app.asyncio, 'sleep', new_callable=AsyncMock) as sleep:
            self.assertTrue(await stream.play(path))
        calls = request.await_args_list
        self.assertEqual(calls[0].args, (4001, {}))
        self.assertEqual(calls[-1].args, (4002, {}))
        blocks = [call.args[1]['block_content'] for call in calls if call.args[0] == 4003]
        self.assertEqual(base64.b64decode(''.join(blocks)), path.read_bytes())
        self.assertTrue(all(call.args[0] in (4001, 4002, 4003) for call in calls))
        sleep.assert_awaited_once_with(app.wav_duration(path) + 2)

    async def test_expired_audiohub_warning_is_not_sent(self):
        stream = app.Go2AudioStream('192.168.123.161')
        with patch.object(stream, 'start', new_callable=AsyncMock), \
                patch.object(stream, '_audiohub_request', new_callable=AsyncMock) as request:
            self.assertFalse(await stream.play(self.create_wav(), expires_at=app.time.monotonic() - 1))
        request.assert_not_awaited()

    async def test_audiohub_upload_failure_still_exits_mode(self):
        stream = app.Go2AudioStream('192.168.123.161')
        with patch.object(stream, 'start', new_callable=AsyncMock), \
                patch.object(stream, 'close', new_callable=AsyncMock) as close, \
                patch.object(stream, '_audiohub_request', side_effect=[None, RuntimeError('upload failed'), None]) as request:
            with self.assertRaisesRegex(RuntimeError, 'upload failed'):
                await stream.play(self.create_wav())
        self.assertEqual(request.await_args_list[-1].args, (4002, {}))
        close.assert_awaited_once()

    async def test_per_utterance_warning_expiring_during_connection_is_not_sent(self):
        stream = app.Go2AudioStream('192.168.123.161')
        clock = SimpleNamespace(now=1.0)
        clock.monotonic = lambda: clock.now

        async def connect():
            clock.now = 3.0

        with patch.object(app, 'Go2AudioStream', return_value=stream), \
                patch.object(app, 'time', clock), \
                patch.object(app, 'synthesize_japanese'), \
                patch.object(app, 'wav_duration', return_value=1.0), \
                patch.object(Path, 'read_bytes', return_value=b'WAV'), \
                patch.object(stream, 'start', side_effect=connect), \
                patch.object(stream, 'close', new_callable=AsyncMock) as close, \
                patch.object(stream, '_audiohub_request', new_callable=AsyncMock) as request:
            self.assertFalse(await app.speak_text('warning', robot_ip=stream.ip, expires_at=2.0))
        request.assert_not_awaited()
        close.assert_awaited_once()

    async def test_audiohub_cancellation_exits_mode(self):
        stream = app.Go2AudioStream('192.168.123.161')
        with patch.object(stream, 'start', new_callable=AsyncMock), \
                patch.object(stream, '_audiohub_request', new_callable=AsyncMock) as request, \
                patch.object(app.asyncio, 'sleep', side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await stream.play(self.create_wav())
        self.assertEqual(request.await_args_list[-1].args, (4002, {}))

    async def test_public_webrtc_path_uses_audiohub_and_reports_volume_restore(self):
        stream = SimpleNamespace(play=AsyncMock(return_value=True), close=AsyncMock(),
                                 playback='audiohub', original_volume=0, restored_volume=0,
                                 api_results=[{'api_id': 4002, 'code': 0}])
        report = {}
        with patch.object(app, 'Go2AudioStream', return_value=stream) as factory:
            await app.play_on_go2(self.create_wav(), robot_ip='192.168.123.161',
                                  aes_key='1' * 32, volume=3, report=report)
        self.assertEqual(factory.call_args.kwargs['playback'], 'audiohub')
        stream.close.assert_awaited_once()
        self.assertEqual(report['status'], 'audiohub_requests_completed')
        self.assertEqual(report['volume_after'], 0)
        self.assertNotIn('1' * 32, json.dumps(report))

    async def test_close_disconnects_even_when_volume_restore_fails(self):
        stream = app.Go2AudioStream('192.168.123.161', volume=3)
        connection = SimpleNamespace(disconnect=AsyncMock())
        stream.connection = connection
        stream.original_volume = 0
        with patch.object(stream, '_set_volume', side_effect=RuntimeError('restore failed')):
            with self.assertRaises(RuntimeError):
                await stream.close()
        connection.disconnect.assert_awaited_once()
        self.assertIsNone(stream.connection)

    async def test_volume_change_waits_for_readback(self):
        stream = app.Go2AudioStream('192.168.123.161', volume=3)
        with patch.object(stream, '_vui_request', new_callable=AsyncMock), \
                patch.object(stream, '_get_volume', side_effect=[0, 3]) as get, \
                patch.object(app.asyncio, 'sleep', new_callable=AsyncMock):
            await stream._set_volume(object(), 3)
        self.assertEqual(get.await_count, 2)

    async def test_invalid_keys_and_volume_fail_without_connecting(self):
        for key in ('bad', 'z' * 32):
            with self.subTest(key=key), self.assertRaises(ValueError):
                app.Go2AudioStream('192.168.123.161', key)
        for value in (-1, 11, True):
            with self.subTest(volume=value), self.assertRaises(ValueError):
                app.Go2AudioStream('192.168.123.161', volume=value)

    async def test_rejected_key_is_not_in_error_message(self):
        class MissingKey(RuntimeError): pass
        class RejectedKey(RuntimeError): pass
        connection = SimpleNamespace(connect=AsyncMock(side_effect=RejectedKey('key=12345678...')),
                                     disconnect=AsyncMock())
        module = SimpleNamespace(AesKeyRequiredError=MissingKey, AesKeyRejectedError=RejectedKey,
                                 QueuedAudioTrack=Mock(), UnitreeWebRTCConnection=Mock(return_value=connection),
                                 WebRTCConnectionMethod=SimpleNamespace(LocalSTA=1))
        stream = app.Go2AudioStream('192.168.123.161', '1' * 32)
        with patch.dict(sys.modules, {'unitree_webrtc_connect': module}):
            with self.assertRaises(RuntimeError) as error:
                await stream.start()
        self.assertNotIn('12345678', str(error.exception))
        connection.disconnect.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
