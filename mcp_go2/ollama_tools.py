"""MCPのツール一覧をOllamaのTool Calling形式にして、1件の候補だけを受け取る。"""
import json
import re
import unicodedata
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from tool_policy import PROMPT, strict_json, validate_call


def choose_tool(text, definitions, root, locations, model='qwen2.5:3b',
                url='http://127.0.0.1:11434/api/chat', timeout=120):
    address = urlsplit(url)
    if (address.scheme != 'http' or address.hostname not in ('127.0.0.1', 'localhost', '::1')
            or address.path != '/api/chat' or address.username or address.password or address.query or address.fragment):
        raise ValueError('Ollamaはローカルのhttp://localhost:ポート/api/chatを指定してください。')
    payload = {'model': model, 'stream': False, 'tools': definitions,
               'messages': [{'role': 'system', 'content': PROMPT + '\n登録済み目的地：' +
                             json.dumps(list(locations), ensure_ascii=False)},
                            {'role': 'user', 'content': text}],
               'options': {'temperature': 0, 'num_predict': 512}}
    request = urllib.request.Request(url, data=json.dumps(payload, allow_nan=False).encode(),
                                     headers={'Content-Type': 'application/json'}, method='POST')
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(1024*1024+1)
        if len(raw) > 1024*1024:
            raise ValueError('Ollamaの回答が大きすぎます。')
        answer = strict_json(raw.decode('utf-8'))
    except urllib.error.HTTPError as exc:
        raise ValueError(f'Ollama HTTP {exc.code}。起動・モデル名・Tool Calling対応を確認してください。') from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError('Ollamaへ接続できないか、応答待ちが期限切れです。動作は開始しません。') from exc
    if not isinstance(answer, dict) or answer.get('done') is not True or answer.get('error') or answer.get('done_reason') == 'length':
        raise ValueError('Ollamaの回答が未完了またはエラーです。')
    message = answer.get('message')
    calls = message.get('tool_calls') if isinstance(message, dict) else None
    if not isinstance(calls, list) or len(calls) != 1 or not isinstance(calls[0], dict):
        raise ValueError('ツールを1つに特定できませんでした。指示を1動作にして確認してください。')
    function = calls[0].get('function')
    return validate_function(function, text, definitions, root, locations)


def validate_function(function, text, definitions, root, locations):
    if not isinstance(function, dict):
        raise ValueError('AIのツール指定が不正です。')
    arguments = function.get('arguments')
    if isinstance(arguments, str):
        arguments = strict_json(arguments)
    if function.get('name') == 'goto_pose':
        normalized = unicodedata.normalize('NFKC', text).lower()
        if not ('座標' in normalized or ('x' in normalized and 'y' in normalized)) or len(re.findall(r'[+-]?\d+(?:\.\d+)?', normalized)) < 2:
            raise ValueError('座標が明示されていないためgoto_poseは実行しません。')
    return validate_call(function.get('name'), arguments, definitions, root, locations)
