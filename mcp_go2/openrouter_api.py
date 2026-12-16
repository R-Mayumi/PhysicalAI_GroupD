"""OpenRouterの音声認識とTool Calling。キーは環境変数または直下.envから読む。"""
import base64
import io
import json
import os
from pathlib import Path
import shlex
import sys
import urllib.error
import urllib.request
import wave

from tool_policy import PROMPT, strict_json

BASE = 'https://openrouter.ai/api/v1/'
KEYS = ('OPENROUTER_API_KEY', 'OPENROUTER_STT_MODEL', 'OPENROUTER_CHAT_MODEL')
DEFAULT_STT = 'openai/whisper-1'
DEFAULT_CHAT = 'openai/gpt-4o-mini'
MAX_AUDIO = 25 * 1024 * 1024


def settings(root):
    """既存のGo2設定は変更しない。環境変数を.envより優先。値をエラーに含めない。"""
    values = {}
    path = Path(root)/'.env'
    if path.is_file():
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip().removeprefix('export ')
            key, separator, raw = line.partition('=')
            key = key.strip()
            if not separator or key not in KEYS:
                continue
            try:
                parts = shlex.split(raw, comments=True)
            except ValueError:
                raise ValueError(f'.envの{key}の引用符を確認してください。') from None
            if len(parts) > 1:
                raise ValueError(f'.envの{key}には値を1つだけ指定してください。')
            values[key] = parts[0] if parts else ''
    for key in KEYS:
        if key in os.environ:
            values[key] = os.environ[key].strip()
    return values


def api_key(root):
    key = settings(root).get('OPENROUTER_API_KEY', '')
    if not key or any(char.isspace() for char in key) or not key.isascii():
        raise ValueError('OPENROUTER_API_KEYが未設定または不正です。プロジェクト直下の.envに設定してください。')
    return key


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('OpenRouter APIの転送先へ認証情報は送信しません。')


def post(endpoint, payload, root, timeout=60):
    if endpoint not in ('audio/transcriptions', 'chat/completions'):
        raise ValueError('未対応のOpenRouter APIです。')
    if not 0 < timeout <= 120:
        raise ValueError('OpenRouterの待ち時間は0秒超〜120秒です。')
    key = api_key(root)
    request = urllib.request.Request(BASE + endpoint,
        data=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8'),
        headers={'Authorization': 'Bearer '+key, 'Content-Type': 'application/json'}, method='POST')
    try:
        opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(1024*1024+1)
    except urllib.error.HTTPError as exc:
        hints = {401:'APIキーを確認してください。', 402:'残高・利用上限を確認してください。',
                 429:'利用頻度の上限です。時間を置いて再度指示してください。'}
        hint = hints.get(exc.code, 'モデル名・APIの対応状況を確認してください。')
        with exc:
            if exc.code == 404:
                # 原文はキーや提供元の内部情報を含む可能性があるため、分類だけ表示する。
                try:
                    error = strict_json(exc.read(8192).decode('utf-8'))
                    message = error.get('error', {}).get('message', '')
                except (ValueError, UnicodeError, AttributeError, OSError):
                    message = ''
                if isinstance(message, str) and 'parameter' in message.lower():
                    hint = '送信パラメーターに対応する接続先がありません。モデルとAPIの対応条件を確認してください。'
                elif isinstance(message, str) and ('data policy' in message.lower() or 'privacy' in message.lower()):
                    hint = 'モデルとOpenRouterのデータポリシー・プロバイダー設定の組み合わせを確認してください。'
        stage = '音声認識' if endpoint == 'audio/transcriptions' else '指示解釈'
        raise ValueError(f'OpenRouter HTTP {exc.code}（{stage}）。'+hint) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError('OpenRouterへの接続に失敗したか、期限切れです。動作は開始しません。') from None
    if len(raw) > 1024*1024:
        raise ValueError('OpenRouterの回答が大きすぎます。')
    try:
        answer = strict_json(raw.decode('utf-8'))
    except (ValueError, UnicodeError):
        raise ValueError('OpenRouterから正しいJSONを受信できませんでした。') from None
    if not isinstance(answer, dict) or answer.get('error'):
        raise ValueError('OpenRouterがエラーを返しました。動作は開始しません。')
    return answer


def choose_tool(text, definitions, root, locations, model=None, timeout=60):
    from ollama_tools import validate_function
    model = model or settings(root).get('OPENROUTER_CHAT_MODEL') or DEFAULT_CHAT
    # parallel_tool_callsは対応先を失う場合があるため送らない。
    # 応答が1ツールだけであることは、下の検査で必ず確認する。
    payload = {'model': model, 'stream': False, 'temperature': 0, 'max_tokens': 512,
               'tools': definitions, 'tool_choice': 'auto',
               'provider': {'require_parameters': True},
               'messages': [{'role':'system', 'content':PROMPT+'\n登録済み目的地：'+json.dumps(list(locations), ensure_ascii=False)},
                            {'role':'user', 'content':text}]}
    answer = post('chat/completions', payload, root, timeout)
    choices = answer.get('choices')
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError('OpenRouterの回答を1つに特定できませんでした。')
    choice = choices[0]
    message = choice.get('message')
    if choice.get('finish_reason') != 'tool_calls' or not isinstance(message, dict) or message.get('refusal'):
        raise ValueError('OpenRouterが指示を確定できませんでした。動作は開始しません。')
    calls = message.get('tool_calls')
    if not isinstance(calls, list) or len(calls) != 1 or not isinstance(calls[0], dict) or calls[0].get('type') != 'function':
        raise ValueError('OpenRouterのツール指定は1動作だけにしてください。')
    return validate_function(calls[0].get('function'), text, definitions, root, locations)


def transcribe_audio(data, audio_format, root, model=None, timeout=60):
    if audio_format not in ('wav','mp3','flac','m4a','ogg','webm','aac'):
        raise ValueError('音声形式はwav/mp3/flac/m4a/ogg/webm/aacにしてください。')
    if not data or len(data) > MAX_AUDIO:
        raise ValueError('音声が空、または25MiBを超えています。')
    model = model or settings(root).get('OPENROUTER_STT_MODEL') or DEFAULT_STT
    payload = {'model':model, 'input_audio':{'data':base64.b64encode(data).decode('ascii'), 'format':audio_format},
               'language':'ja'}
    answer = post('audio/transcriptions', payload, root, timeout)
    text = answer.get('text')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('音声から文字を認識できませんでした。動作は開始しません。')
    return text.strip()


def recording_wav(audio):
    """既存録音は16kHzモノラルfloat32。無音検査後にPCM16のWAVへ。"""
    import numpy as np
    samples = (np.clip(audio, -1, 1) * 32767).astype('<i2')
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(samples.tobytes())
    return buffer.getvalue()


def transcribe(args):
    from speech_input import legacy, record_audio
    # キーがなければ録音を始めない。送信先URLは固定。
    api_key(args.project_root)
    if args.audio_file:
        print('音声ファイルを読み込んでいます…', file=sys.stderr, flush=True)
        path = args.audio_file.expanduser().resolve()
        with path.open('rb') as source:
            data = source.read(MAX_AUDIO+1)
        audio_format = path.suffix.lower().removeprefix('.')
    else:
        app = legacy(args.project_root)
        audio = record_audio(args, app)
        data, audio_format = recording_wav(app.prepare_speech_audio(audio)), 'wav'
    print('OpenRouterで文字起こし中…', file=sys.stderr, flush=True)
    return transcribe_audio(data, audio_format, args.project_root,
                            getattr(args, 'stt_model', None), getattr(args, 'openrouter_timeout', 60))
