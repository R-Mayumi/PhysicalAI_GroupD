"""代替Ollama HTTP＋実際のMCP stdio＋Python起動。音声モデル・実機は代替。"""
import asyncio
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import ANY, Mock, patch

import speech_input
import voice_client
from ollama_tools import choose_tool
from tool_policy import destinations, strict_json

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payloads=[]
        cls.response={}
        cls.code=200
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                cls.payloads.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                self.send_response(cls.code)
                self.end_headers()
                self.wfile.write(cls.response if isinstance(cls.response,bytes) else json.dumps(cls.response).encode())
            def log_message(self,*args):
                pass
        cls.http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown();cls.http.server_close();cls.thread.join()

    def setUp(self):
        type(self).payloads.clear()
        type(self).code=200
        self.reply('action',{'name':'shake_hand'})
        self.err=io.StringIO()
        self.patch_stderr=patch.object(sys,'stderr',self.err)
        self.patch_stderr.start();self.addCleanup(self.patch_stderr.stop)

    def reply(self,name,args):
        type(self).response={'done':True,'message':{'tool_calls':[{'function':{'name':name,'arguments':args}}]}}

    def args(self,*source):
        return voice_client.parser().parse_args([*source,'--project-root',str(ROOT),
               '--ollama-url',f'http://127.0.0.1:{self.http.server_port}/api/chat'])

    def run_client(self,*source):
        return asyncio.run(voice_client.run(self.args(*source)))

    def test_whisper_transcript_reaches_http_mcp_and_action_cli(self):
        with patch.object(voice_client,'read_text',return_value='お手') as speech:
            result=self.run_client('--voice')
        speech.assert_called_once()
        self.assertEqual(result['input_source'],'whisper')
        self.assertEqual(result['tool'],'action')
        self.assertEqual(self.payloads[0]['messages'][-1]['content'],'お手')
        self.assertIn('goto_pose',[t['function']['name'] for t in self.payloads[0]['tools']])
        self.assertNotIn('job_status',[t['function']['name'] for t in self.payloads[0]['tools']])
        output=json.loads(result['job']['output_tail'])
        self.assertEqual(output['actions'][0]['action'],'shake_hand')
        self.assertEqual(output['provenance']['engine'],'json')
        self.assertFalse(output['real_robot_enabled'])
        self.assertEqual(result['job']['exit_code'],0)
        self.assertTrue(result['mcp_used'])

    def test_text_sit_and_surroundings_reach_existing_cli(self):
        for text,name in [('お座り','sit_down'),('周り見て','inspect_surroundings')]:
            self.reply('action',{'name':name})
            result=self.run_client('--text',text)
            output=json.loads(result['job']['output_tail'])
            self.assertEqual(output['actions'][0]['action'],name)
            self.assertEqual(result['job']['exit_code'],0)
            if name=='inspect_surroundings':
                self.assertEqual(output['environment']['geometry_status'],'not_observed')

    def test_coordinate_navigation_uses_original_entry_in_mock(self):
        self.reply('goto_pose',{'x':-1.0,'y':2.0,'yaw':0.3})
        result=self.run_client('--text','地図座標x=-1、y=2、向き0.3radに移動して')
        output=json.loads(result['job']['output_tail'])
        self.assertEqual(Path(output['target_script']).name,'go2_goto.py')
        self.assertEqual(output['arguments'],['--','-1.0','2.0','0.3'])
        self.assertFalse(output['hardware_executed'])

    def test_named_destination_uses_registered_map_and_goto_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            folder=root/'make_code/navigation';folder.mkdir(parents=True)
            (folder/'map.json').write_text(json.dumps({'机':{'x':1,'y':2,'yaw':0}}))
            (folder/'goto.py').write_text('raise RuntimeError("実機用を起動した")')
            perception = root/'make_code/perception'; perception.mkdir(parents=True)
            (perception/'mode3.py').write_text('raise RuntimeError("認識用を起動した")')
            (root/'go2_voice_Yoshida.py').write_bytes((ROOT/'go2_voice_Yoshida.py').read_bytes())
            args=self.args('--text','机に行って');args.project_root=root
            self.reply('goto_location',{'location':'机'})
            result=asyncio.run(voice_client.run(args))
            self.assertIn('机',self.payloads[-1]['messages'][0]['content'])
            output=json.loads(result['job']['output_tail'])
            self.assertEqual(Path(output['target_script']).name,'goto.py')
            self.assertEqual(output['arguments'],['机'])

    def test_stop_bypasses_ollama_but_uses_mcp(self):
        result=self.run_client('--text','止まって')
        self.assertEqual(self.payloads,[])
        self.assertEqual(result['interpreter'],'stop_override')
        self.assertEqual(json.loads(result['job']['output_tail'])['actions'][0]['action'],'stop')

    def test_questions_and_negation_never_open_mcp_or_http(self):
        for text in ('前に進まないで','お手できますか？'):
            with patch.object(voice_client,'connection') as connect:
                with self.assertRaises(ValueError):
                    self.run_client('--text',text)
                connect.assert_not_called()
        self.assertEqual(self.payloads,[])

    def test_bad_candidates_never_call_mcp_execution(self):
        cases=[([],{}),('unknown',{}),('job_status',{'job_id':'invented'}),
               ('action',{'name':'shake_hand','params':{'duration_s':1}}),
               ('action',{'name':'forward','params':{'distance_m':10}}),
               ('goto_location',{'location':'未登録'}),('goto_pose',{'x':True,'y':0}),
               ('stop',{'extra':'not allowed'})]
        for name,args in cases:
            self.reply(name,args)
            with self.subTest(name=name,args=args),patch.object(voice_client,'execute') as execute:
                with self.assertRaises((ValueError,voice_client.ValidationError)):
                    self.run_client('--text','指示を実行して')
                execute.assert_not_called()

    def test_multiple_or_no_tool_calls_and_incomplete_response_reject(self):
        originals=[{'done':True,'message':{'tool_calls':[]}},
                   {'done':False,'message':{}},
                   {'done':True,'done_reason':'length','message':{}},
                   {'done':True,'message':{'tool_calls':[{},{}]}},b'{invalid json']
        for reply in originals:
            type(self).response=reply
            with patch.object(voice_client,'execute') as execute:
                with self.assertRaises(ValueError):
                    self.run_client('--text','進んで')
                execute.assert_not_called()

    def test_http_error_does_not_fall_back_to_rule(self):
        type(self).code=404
        with patch.object(voice_client,'execute') as execute:
            with self.assertRaisesRegex(ValueError,'HTTP 404'):
                self.run_client('--text','お手')
            execute.assert_not_called()

    def test_whisper_error_never_reaches_mcp(self):
        with patch.object(voice_client,'read_text',side_effect=ValueError('音声なし')), \
             patch.object(voice_client,'connection') as connect:
            with self.assertRaises(ValueError):
                self.run_client('--voice')
            connect.assert_not_called()

    def test_schema_and_duplicate_json_are_checked(self):
        with self.assertRaises(ValueError):
            strict_json('{"x":1,"x":2}')
        with self.assertRaises(ValueError):
            strict_json('{"x":NaN}')
        with self.assertRaises(ValueError):
            strict_json('{"x":1e999}')
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(destinations(temp),{})

    def test_speech_subprocess_arguments_and_failures(self):
        import subprocess
        args=self.args('--voice','--device','3')
        with patch.object(speech_input.subprocess,'run',return_value=Mock(returncode=0,stdout='{"text":"お手"}',stderr='')) as run:
            self.assertEqual(speech_input.read_text(args),'お手')
            command=run.call_args.args[0]
            self.assertEqual(command[0],args.robot_python)
            self.assertIn('--voice',command)
            self.assertIn('3',command)
        for result in (Mock(returncode=2,stdout='',stderr='録音失敗'),subprocess.TimeoutExpired('whisper',180)):
            options={'side_effect':result} if isinstance(result,Exception) else {'return_value':result}
            with patch.object(speech_input.subprocess,'run',**options):
                with self.assertRaises(ValueError):
                    speech_input.read_text(args)

    def test_saved_audio_uses_whisper_without_microphone(self):
        from types import ModuleType
        args=self.args('--audio-file','saved.wav')
        app=Mock();app.transcribe_speech.return_value='机に行って'
        audio=ModuleType('faster_whisper.audio');audio.decode_audio=Mock(return_value='decoded-audio')
        parent=ModuleType('faster_whisper');parent.__path__=[]
        with patch.object(speech_input,'legacy',return_value=app), patch.dict(sys.modules,{'faster_whisper':parent,'faster_whisper.audio':audio}):
            self.assertEqual(speech_input.transcribe(args),'机に行って')
        app.record.assert_not_called()
        audio.decode_audio.assert_called_once_with(str(Path('saved.wav').resolve()),sampling_rate=16000)
        app.transcribe_speech.assert_called_once_with(app.load_whisper_model.return_value,'decoded-audio')

    def test_speech_adapter_reuses_recording_and_whisper_transcription(self):
        args=self.args('--voice','--countdown','0')
        app=Mock();app.transcribe_speech.return_value='周り見て'
        with patch.object(speech_input,'legacy',return_value=app):
            self.assertEqual(speech_input.transcribe(args),'周り見て')
        app.load_whisper_model.assert_called_once_with('auto')
        app.record.assert_called_once_with(5,app.microphone.return_value,progress=ANY)
        app.transcribe_speech.assert_called_once_with(app.load_whisper_model.return_value,app.record.return_value)


if __name__=='__main__':
    unittest.main()
