"""OpenRouterは模擬応答で検証。実キー・有料API・実機を使用しない。"""
import asyncio
import base64
from contextlib import asynccontextmanager
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import urllib.error

import openrouter_api as api
import speech_input
import voice_client

ROOT = Path(__file__).resolve().parents[1]
DEFINITIONS = [{'type':'function', 'function':{'name':'action', 'parameters':{
    'type':'object', 'required':['name'], 'additionalProperties':False,
    'properties':{'name':{'type':'string'}}}}}]


def reply(name='action', arguments=None):
    return {'choices':[{'finish_reason':'tool_calls', 'message':{
        'tool_calls':[{'type':'function', 'function':{
            'name':name, 'arguments':json.dumps(arguments or {'name':'shake_hand'})}}]}}]}


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        cleaner = patch.dict(os.environ, {}, clear=True)
        cleaner.start(); self.addCleanup(cleaner.stop)

    def test_environment_overrides_dotenv_and_network_setting_ignored(self):
        (self.root/'.env').write_text('GO2_NET_IF=eth0\nOPENROUTER_API_KEY="example-file-key"\nOPENROUTER_CHAT_MODEL=openai/gpt-4o-mini # model\n')
        with patch.dict(os.environ, {'OPENROUTER_API_KEY':'example-env-key'}):
            values = api.settings(self.root)
        self.assertEqual(values['OPENROUTER_API_KEY'], 'example-env-key')
        self.assertNotIn('GO2_NET_IF', values)
        self.assertEqual(values['OPENROUTER_CHAT_MODEL'], 'openai/gpt-4o-mini')

    def test_invalid_key_error_does_not_echo_value(self):
        for key in ['', 'secret key value', 'secret\nvalue']:
            with patch.dict(os.environ, {'OPENROUTER_API_KEY':key}):
                with self.assertRaises(ValueError) as caught:
                    api.api_key(self.root)
                self.assertNotIn('secret', str(caught.exception))

    def test_dotenv_is_parsed_without_executing_commands(self):
        (self.root/'.env').write_text("OPENROUTER_API_KEY='$(echo do-not-execute)'\n")
        self.assertEqual(api.settings(self.root)['OPENROUTER_API_KEY'], '$(echo do-not-execute)')

    def test_post_sends_key_only_in_header_to_fixed_https_endpoint(self):
        response = Mock(); response.read.return_value=b'{"text":"hello"}'
        response.__enter__=Mock(return_value=response); response.__exit__=Mock(return_value=False)
        opener = Mock(); opener.open.return_value=response
        with patch.dict(os.environ, {'OPENROUTER_API_KEY':'test-only-key'}), patch.object(api.urllib.request,'build_opener',return_value=opener):
            self.assertEqual(api.post('audio/transcriptions', {'model':'test'}, self.root)['text'], 'hello')
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, 'https://openrouter.ai/api/v1/audio/transcriptions')
        self.assertEqual(request.get_header('Authorization'), 'Bearer test-only-key')
        self.assertNotIn(b'test-only-key', request.data)

    def test_http_errors_are_sanitized_and_never_retried(self):
        for status in (401,402,404,429,500):
            error = urllib.error.HTTPError(api.BASE, status, 'private-provider-detail', {}, io.BytesIO(b'private-key-echo'))
            opener = Mock(); opener.open.side_effect=error
            with patch.dict(os.environ, {'OPENROUTER_API_KEY':'private-key'}), patch.object(api.urllib.request,'build_opener',return_value=opener):
                with self.assertRaisesRegex(ValueError, f'HTTP {status}') as caught:
                    api.post('chat/completions', {}, self.root)
            self.assertNotIn('private', str(caught.exception))
            self.assertEqual(opener.open.call_count,1)

    def test_parameter_404_identifies_stage_without_exposing_response(self):
        for endpoint, stage in [('audio/transcriptions', '音声認識'), ('chat/completions', '指示解釈')]:
            with self.subTest(endpoint=endpoint):
                body = json.dumps({'error': {'message':
                    'No endpoints found that can handle the requested parameters. private-key-echo'}}).encode()
                error = urllib.error.HTTPError(api.BASE+endpoint, 404, 'private-detail', {}, io.BytesIO(body))
                opener = Mock()
                opener.open.side_effect = error
                with patch.dict(os.environ, {'OPENROUTER_API_KEY':'private-key'}), \
                        patch.object(api.urllib.request, 'build_opener', return_value=opener):
                    with self.assertRaisesRegex(ValueError, 'HTTP 404') as caught:
                        api.post(endpoint, {}, self.root)
                message = str(caught.exception)
                self.assertIn(stage, message)
                self.assertIn('送信パラメーター', message)
                self.assertNotIn('private', message)
                self.assertEqual(opener.open.call_count, 1)

    def test_redirect_never_forwards_credentials(self):
        with self.assertRaisesRegex(ValueError, '認証情報'):
            api.NoRedirect().redirect_request(None,None,302,'',{},'https://other.example')

    def test_transcription_encodes_audio_and_uses_japanese(self):
        with patch.object(api,'post',return_value={'text':' 前に進んで '}) as post:
            text = api.transcribe_audio(b'example-audio','wav',self.root)
        self.assertEqual(text,'前に進んで')
        payload = post.call_args.args[1]
        self.assertEqual(base64.b64decode(payload['input_audio']['data']), b'example-audio')
        self.assertEqual(payload['language'],'ja')
        self.assertEqual(payload['model'],api.DEFAULT_STT)

    def test_invalid_or_oversized_audio_does_not_call_api(self):
        with patch.object(api,'post') as post:
            for data,kind in [(b'', 'wav'),(b'x', 'exe')]:
                with self.assertRaises(ValueError): api.transcribe_audio(data,kind,self.root)
            with patch.object(api,'MAX_AUDIO',3):
                with self.assertRaises(ValueError): api.transcribe_audio(b'1234','wav',self.root)
        post.assert_not_called()

    def test_empty_transcription_is_rejected(self):
        for answer in ({}, {'text':''}, {'text':None}, {'text':'  '}):
            with patch.object(api,'post',return_value=answer):
                with self.assertRaises(ValueError): api.transcribe_audio(b'x','wav',self.root)

    def test_valid_call_uses_existing_schema_and_safety_checks(self):
        with patch.object(api,'post',return_value=reply()) as post:
            self.assertEqual(api.choose_tool('お手',DEFINITIONS,ROOT,{}), ('action',{'name':'shake_hand'}))
        payload = post.call_args.args[1]
        self.assertNotIn('parallel_tool_calls',payload)
        self.assertTrue(payload['provider']['require_parameters'])
        self.assertIn('勝手に動作を追加',payload['messages'][0]['content'])

    def test_incomplete_multiple_missing_or_refused_calls_are_rejected(self):
        answers = [{}, {'choices':[]}, reply(), reply(), reply()]
        answers[2]['choices'][0]['finish_reason']='length'
        answers[3]['choices'][0]['message']['tool_calls'] *= 2
        answers[4]['choices'][0]['message']['refusal']='cannot comply'
        for answer in answers:
            with patch.object(api,'post',return_value=answer):
                with self.assertRaises(ValueError): api.choose_tool('お手',DEFINITIONS,ROOT,{})

    def test_unknown_action_and_duplicate_arguments_rejected(self):
        for answer in (reply(arguments={'name':'run_shell'}), reply()):
            if answer['choices'][0]['message']['tool_calls'][0]['function']['arguments'] == '{"name": "shake_hand"}':
                answer['choices'][0]['message']['tool_calls'][0]['function']['arguments']='{"name":"stand","name":"sit"}'
            with patch.object(api,'post',return_value=answer):
                with self.assertRaises(ValueError): api.choose_tool('実行して',DEFINITIONS,ROOT,{})

    def test_saved_audio_never_loads_local_whisper_or_records(self):
        path = self.root/'clip.wav'; path.write_bytes(b'audio')
        args = SimpleNamespace(project_root=self.root,audio_file=path,stt_model='test-stt',openrouter_timeout=30)
        with patch.object(api,'api_key',return_value='test-only'), patch.object(api,'transcribe_audio',return_value='お手') as send, patch.object(speech_input,'legacy') as legacy:
            self.assertEqual(api.transcribe(args),'お手')
        legacy.assert_not_called()
        self.assertEqual(send.call_args.args, (b'audio','wav',self.root,'test-stt',30))

    def test_transcription_child_does_not_require_mcp_or_jsonschema(self):
        audio = self.root/'command.wav'
        audio.write_bytes(b'test-audio')
        (self.root/'.env').write_text('OPENROUTER_API_KEY=test-only-key\n')
        program = '''
import importlib.abc
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

class NoMcpDependencies(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('mcp', 'jsonschema'):
            raise ModuleNotFoundError("No module named '" + fullname + "'", name=fullname)

sys.meta_path.insert(0, NoMcpDependencies())
sys.path.insert(0, sys.argv[1])
import openrouter_api as api
import speech_input

response = Mock()
response.read.return_value = json.dumps({'text': '前に進んで'}).encode('utf-8')
response.__enter__ = Mock(return_value=response)
response.__exit__ = Mock(return_value=False)
opener = Mock()
opener.open.return_value = response
args = SimpleNamespace(project_root=Path(sys.argv[2]), audio_file=Path(sys.argv[3]),
                       speech_engine='openrouter', stt_model='test-stt', openrouter_timeout=1)
with patch.object(api.urllib.request, 'build_opener', return_value=opener):
    text = speech_input.transcribe(args)
print(json.dumps({'text': text}, ensure_ascii=False))
'''
        result = subprocess.run(
            [sys.executable, '-B', '-c', program, str(Path(__file__).resolve().parent),
             str(self.root), str(audio)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'text': '前に進んで'})

    def test_missing_key_prevents_microphone_access(self):
        args = SimpleNamespace(project_root=self.root,audio_file=None)
        with patch.object(speech_input,'legacy') as legacy:
            with self.assertRaisesRegex(ValueError,'OPENROUTER_API_KEY'): api.transcribe(args)
        legacy.assert_not_called()

    def test_child_command_contains_engine_but_never_key(self):
        args = voice_client.parser().parse_args(['--voice','--speech-engine','openrouter','--stt-model','test-stt'])
        result = Mock(returncode=0,stdout='{"text":"お手"}',stderr='')
        with patch.object(speech_input.subprocess,'run',return_value=result) as run:
            self.assertEqual(speech_input.read_text(args),'お手')
        command = run.call_args.args[0]
        self.assertEqual(command[command.index('--speech-engine')+1],'openrouter')
        self.assertEqual(command[command.index('--stt-model')+1],'test-stt')
        self.assertFalse(any('API_KEY' in value for value in command))


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_openrouter_candidate_reaches_mcp_and_returns_provider(self):
        tool = SimpleNamespace(name='action',description='action',input_schema=DEFINITIONS[0]['function']['parameters'])
        client = SimpleNamespace(list_tools=Mock())
        async def list_tools(): return SimpleNamespace(tools=[tool])
        client.list_tools = list_tools
        @asynccontextmanager
        async def connection(args): yield client
        args = voice_client.parser().parse_args(['--text','お手','--interpreter','openrouter'])
        async def execute(*args, **kwargs): return {'exit_code':0,'feedback':['指令送信完了']}
        with patch.object(voice_client,'connection',connection), patch.object(voice_client,'choose_remote',return_value=('action',{'name':'shake_hand'})) as choose, patch.object(voice_client,'execute',side_effect=execute):
            result = await voice_client.run(args)
        choose.assert_called_once()
        self.assertEqual(result['interpreter'],'openrouter')
        self.assertEqual(result['feedback'],['指令送信完了'])

    async def test_remote_failure_never_executes_mcp_action(self):
        @asynccontextmanager
        async def connection(args):
            client = Mock()
            async def list_tools(): return SimpleNamespace(tools=[])
            client.list_tools=list_tools
            yield client
        args = voice_client.parser().parse_args(['--text','お手','--interpreter','openrouter'])
        with patch.object(voice_client,'connection',connection), patch.object(voice_client,'choose_remote',side_effect=ValueError('HTTP 401')), patch.object(voice_client,'execute') as execute:
            with self.assertRaisesRegex(ValueError,'401'): await voice_client.run(args)
        execute.assert_not_called()


class EndToEndTests(unittest.IsolatedAsyncioTestCase):
    async def test_audio_text_tool_and_actual_mcp_child_in_mock_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory)/'clip.wav'; audio.write_bytes(b'fake-audio')
            args = voice_client.parser().parse_args(['--audio-file',str(audio),'--speech-engine','openrouter','--interpreter','openrouter','--project-root',str(ROOT)])
            # 録音とクラウドだけ代替。MCPのstdio通信・子Pythonの起動は実際に実行する。
            with patch.object(api,'api_key',return_value='test-only'), patch.object(api,'post',side_effect=[{'text':'お手'}, reply()]) as post, patch.object(voice_client,'read_text',side_effect=speech_input.transcribe):
                result = await voice_client.run(args)
        self.assertEqual([call.args[0] for call in post.call_args_list], ['audio/transcriptions','chat/completions'])
        self.assertEqual(result['input_source'],'openrouter')
        self.assertEqual(result['interpreter'],'openrouter')
        self.assertEqual(result['job']['exit_code'],0)
        output = json.loads(result['job']['output_tail'])
        self.assertEqual(output['actions'][0]['action'],'shake_hand')
        self.assertFalse(output['real_robot_enabled'])
