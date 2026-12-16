"""Ollama経路の回帰検査。HTTP代替サーバーを使い、実モデル・実機は呼ばない。"""
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
import urllib.error
from unittest.mock import patch

import go2_voice_Yoshida as app


class OllamaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests = []
        cls.reply = None
        cls.http_status = 200

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                cls.requests.append((self.path, body))
                data = cls.reply if isinstance(cls.reply, bytes) else json.dumps(cls.reply).encode()
                self.send_response(cls.http_status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join(timeout=2)

    def setUp(self):
        type(self).requests.clear()
        type(self).http_status = 200
        self.document = app.envelope([app.raw_action('forward', {'distance_m': .1})])
        self.set_reply(self.document)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stdout = self.stack.enter_context(patch.object(sys, 'stdout', new_callable=io.StringIO))
        self.stderr = self.stack.enter_context(patch.object(sys, 'stderr', new_callable=io.StringIO))
        original_request = app.urllib.request.Request
        self.urls = []

        def route(url, *args, **kwargs):
            self.urls.append(url)
            # テスト内だけ宛先を代替サーバーへ変更。urllibのHTTP送受信は実行する。
            self.assertEqual(url, 'http://127.0.0.1:11434/api/chat')
            return original_request(f'http://127.0.0.1:{self.server.server_port}/api/chat', *args, **kwargs)

        self.stack.enter_context(patch.object(app.urllib.request, 'Request', side_effect=route))

    def set_reply(self, document, **extra):
        type(self).reply = {'done': True, 'done_reason': 'stop',
                            'message': {'role': 'assistant', 'content': json.dumps(document)}, **extra}

    def test_gesture_answers_are_validated_and_simulated_through_http(self):
        for text, name in [('お手','shake_hand'),('お座り','sit_down')]:
            self.stdout.seek(0)
            self.stdout.truncate()
            self.set_reply(app.envelope([app.raw_action(name)]))
            self.assertEqual(app.main(['--text',text,'--mode','mock']),0)
            result = json.loads(self.stdout.getvalue())
            self.assertEqual(result['actions'][0]['action'],name)
            self.assertFalse(result['real_robot_enabled'])
            variants = self.requests[-1][1]['format']['properties']['actions']['items']['oneOf']
            self.assertIn(name,[v['properties']['action']['const'] for v in variants])
        self.assertEqual(len(self.requests),2)

    def test_environment_action_reaches_ollama_schema(self):
        self.set_reply(app.envelope([app.raw_action('inspect_surroundings')]))
        self.assertEqual(app.main(['--text', '周り見て', '--mode', 'mock']), 0)
        self.assertEqual(len(self.requests), 1)
        result = json.loads(self.stdout.getvalue())
        self.assertEqual(result['actions'][0]['action'], 'inspect_surroundings')
        self.assertEqual(result['provenance']['engine'], 'ollama')
        self.assertEqual(result['environment']['geometry_status'], 'not_observed')
        self.assertFalse(result['motion_commands_sent'])

    def test_default_text_reaches_http_and_uses_model_reply(self):
        with patch.object(app, 'parse_rule', side_effect=AssertionError('ruleへ迂回した')):
            self.assertEqual(app.main(['--text', '10cmだけ前へ移動してください']), 0)
        self.assertEqual(len(self.requests), 1)
        path, payload = self.requests[0]
        self.assertEqual(path, '/api/chat')
        self.assertEqual(payload['model'], 'qwen2.5:3b')
        self.assertFalse(payload['stream'])
        self.assertEqual(payload['format'], app.command_schema())
        self.assertIn('JSON Schema:', payload['messages'][0]['content'])
        self.assertEqual(payload['messages'][1]['content'], '10cmだけ前へ移動してください')
        result = json.loads(self.stdout.getvalue())
        self.assertEqual(result['actions'][0]['params']['distance_m'], .1)
        self.assertEqual(result['provenance']['engine'], 'ollama')
        self.assertEqual(result['provenance']['model_requested'], 'qwen2.5:3b')
        self.assertFalse(result['real_robot_enabled'])
        self.assertIn('Ollamaの回答を受信', self.stderr.getvalue())

    def test_default_mock_executes_received_compound_plan(self):
        self.set_reply(app.envelope([app.raw_action('forward', {'distance_m': .1}), app.raw_action('right')]))
        self.assertEqual(app.main(['--text', '10cm進んだ後に右へ向いて', '--mode', 'mock']), 0)
        result = json.loads(self.stdout.getvalue())
        self.assertEqual([a['action'] for a in result['actions']], ['forward', 'right'])
        self.assertEqual(sum(e['event'] == 'mock_stop_requested' for e in result['events']), 2)
        self.assertEqual(len(self.requests), 1)

    def test_custom_model_and_timeout_are_forwarded(self):
        opener = app.urllib.request.build_opener(app.urllib.request.ProxyHandler({}))
        with patch.object(app.urllib.request, 'build_opener', return_value=opener), \
                patch.object(opener, 'open', wraps=opener.open) as opened:
            self.assertEqual(app.main(['--text', '進んで', '--model', 'local-model:tag',
                                       '--ollama-timeout', '45']), 0)
        self.assertEqual(self.requests[0][1]['model'], 'local-model:tag')
        self.assertEqual(opened.call_args.kwargs['timeout'], 45)

    def test_explicit_rule_never_calls_ollama(self):
        with patch.object(app, 'parse_ollama', side_effect=AssertionError('AIを呼んだ')):
            self.assertEqual(app.main(['--text', '前に進んで', '--engine', 'rule']), 0)
        self.assertEqual(self.requests, [])
        self.assertEqual(json.loads(self.stdout.getvalue())['provenance']['engine'], 'rule')

    def test_stop_overrides_default_ollama(self):
        with patch.object(app, 'parse_ollama', side_effect=AssertionError('停止でAIを待った')):
            self.assertEqual(app.main(['--text', '止まって']), 0)
        result = json.loads(self.stdout.getvalue())
        self.assertEqual(result['actions'][0]['action'], 'stop')
        self.assertEqual(result['provenance']['engine'], 'stop_override')
        self.assertIsNone(result['provenance']['model_requested'])
        self.assertEqual(self.requests, [])

    def test_negation_and_question_reject_before_ollama(self):
        for text in ['前に進まないで', '前に進めますか？']:
            with self.subTest(text=text), patch.object(app, 'execute_real') as execute:
                self.assertEqual(app.main(['--text', text, '--mode', 'real']), 2)
                execute.assert_not_called()
        self.assertEqual(self.requests, [])

    def test_bad_candidates_reject_before_any_real_execution(self):
        for document in [app.envelope([]), app.envelope([app.raw_action('forward', {'duration_s': 5})]),
                         app.envelope([app.raw_action('jump')]),
                         app.envelope([app.raw_action('forward'), app.raw_action('forward')])]:
            self.set_reply(document)
            with self.subTest(document=document), patch.object(app, 'execute_real') as execute:
                self.assertEqual(app.main(['--text', '進んで', '--mode', 'real']), 2)
                execute.assert_not_called()

    def test_invalid_incomplete_and_empty_responses_reject(self):
        for reply in [b'not JSON', {'done': False},
                      {'done': True, 'done_reason': 'length', 'message': {'content': '{}'}},
                      {'done': True, 'message': {'content': ''}},
                      {'done': True, 'message': {'content': 'not JSON'}}]:
            type(self).reply = reply
            with self.subTest(reply=reply), patch.object(app, 'execute_real') as execute:
                self.assertEqual(app.main(['--text', '進んで', '--mode', 'real']), 2)
                execute.assert_not_called()

    def test_http_model_error_includes_setup_hint(self):
        type(self).http_status = 404
        type(self).reply = {'error': 'model not found'}
        self.assertEqual(app.main(['--text', '進んで']), 2)
        self.assertIn('HTTP 404', self.stderr.getvalue())
        self.assertIn('ollama list', self.stderr.getvalue())

    def test_connection_failure_never_falls_back_or_sends(self):
        opener = unittest.mock.Mock()
        opener.open.side_effect = urllib.error.URLError('connection refused')
        with patch.object(app.urllib.request, 'build_opener', return_value=opener), \
                patch.object(app, 'parse_rule') as rule, patch.object(app, 'execute_real') as execute:
            self.assertEqual(app.main(['--text', '前に進んで', '--mode', 'real']), 2)
        rule.assert_not_called()
        execute.assert_not_called()
        self.assertIn('ollama serve', self.stderr.getvalue())

    def test_invalid_timeouts_reject_without_http(self):
        for value in ['0', '-1', 'nan', 'inf', '601']:
            with self.subTest(value=value):
                self.assertEqual(app.main(['--text', '進んで', '--ollama-timeout', value]), 2)
        self.assertEqual(self.requests, [])

    def test_voice_and_audio_file_use_ollama_by_default(self):
        for source in [['--voice', '--countdown', '0'], ['--audio-file', 'sample.wav']]:
            with self.subTest(source=source), \
                    patch.object(app, 'load_whisper_model'), patch.object(app, 'record', return_value='audio'), \
                    patch.object(app, 'microphone', return_value=0), \
                    patch.object(app, 'transcribe_speech', return_value='前方へ移動して'), \
                    patch.dict(sys.modules, {'faster_whisper.audio': unittest.mock.Mock()}):
                self.assertEqual(app.main(source), 0)
                self.assertEqual(self.requests[-1][1]['messages'][1]['content'], '前方へ移動して')
        self.assertEqual(len(self.requests), 2)

    def test_explicit_json_never_needs_ollama(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'request.json'
            path.write_text(json.dumps(self.document))
            self.assertEqual(app.main(['--input-json', str(path)]), 0)
        self.assertEqual(json.loads(self.stdout.getvalue())['provenance']['engine'], 'json')
        self.assertEqual(self.requests, [])


if __name__ == '__main__':
    unittest.main()
