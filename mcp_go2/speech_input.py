"""既存Python環境で録音し、WhisperまたはOpenRouterで日本語テキストを返す。"""
import argparse
from contextlib import redirect_stdout
from functools import lru_cache
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import time


@lru_cache(maxsize=4)
def legacy(root):
    path = Path(root)/'go2_voice_Yoshida.py'
    spec = importlib.util.spec_from_file_location('go2_voice_backend', path)
    module = importlib.util.module_from_spec(spec)
    # 隣接する状態ログ等のモジュールも、起動元に依存せず読み込む。
    parent = str(Path(root).resolve())
    if parent not in sys.path:
        sys.path.insert(0, parent)
    spec.loader.exec_module(module)
    return module


def add_input_arguments(parser, required=True):
    source = parser.add_mutually_exclusive_group(required=required)
    source.add_argument('--text', help='文字で指示する（録音を省略）')
    source.add_argument('--voice', action='store_true', help='1回録音して指定した音声認識で文字起こし')
    source.add_argument('--audio-file', type=Path, help='保存音声を文字起こし')
    parser.add_argument('--speech-engine', choices=['whisper', 'openrouter'], default='whisper')
    parser.add_argument('--stt-model', help='OpenRouterの音声認識モデルID。省略時は.envまたはopenai/whisper-1')
    parser.add_argument('--openrouter-timeout', type=float, default=60)
    parser.add_argument('--whisper-model', default='auto')
    parser.add_argument('--device')
    parser.add_argument('--seconds', type=float, default=5, help='録音時間（秒、既定5）')
    parser.add_argument('--countdown', type=int, default=3, help='録音開始までの待機（秒、既定3）')


def record_audio(args, app):
    device = app.microphone(args.device)
    print('「録音開始」が出たら、指示を1つ話してください。', file=sys.stderr, flush=True)
    for number in range(args.countdown, 0, -1):
        print(f'録音まであと {number} 秒', file=sys.stderr, flush=True)
        time.sleep(1)

    def remaining(seconds):
        seconds = math.ceil(seconds * 10) / 10
        print(f'録音中：残り {seconds:g} 秒', file=sys.stderr, flush=True)

    audio = app.record(args.seconds, device, progress=remaining)
    print('録音終了。', file=sys.stderr, flush=True)
    return audio


def transcribe(args):
    if getattr(args, 'speech_engine', 'whisper') == 'openrouter':
        from openrouter_api import transcribe as remote_transcribe
        return remote_transcribe(args)
    app = legacy(args.project_root)
    print('音声認識モデルを読み込んでいます（Whisper）…', file=sys.stderr, flush=True)
    model = app.load_whisper_model(args.whisper_model)
    if args.audio_file:
        print('音声ファイルを読み込んでいます…', file=sys.stderr, flush=True)
        from faster_whisper.audio import decode_audio
        audio = decode_audio(str(args.audio_file.resolve()), sampling_rate=16000)
    else:
        audio = record_audio(args, app)
    print('Whisperで文字起こし中…', file=sys.stderr, flush=True)
    return app.transcribe_speech(model, audio)


def read_text(args):
    if args.text is not None:
        return args.text.strip()
    command = [args.robot_python, '-u', str(Path(__file__).resolve()), '--project-root', str(args.project_root),
               '--whisper-model', args.whisper_model, '--seconds', str(args.seconds),
               '--countdown', str(args.countdown)]
    engine = getattr(args, 'speech_engine', 'whisper')
    command += ['--speech-engine', engine, '--openrouter-timeout', str(getattr(args, 'openrouter_timeout', 60))]
    if getattr(args, 'stt_model', None):
        command += ['--stt-model', args.stt_model]
    command += ['--audio-file', str(args.audio_file.resolve())] if args.audio_file else ['--voice']
    if args.device:
        command += ['--device', args.device]
    try:
        # JSONの標準出力だけ回収し、録音案内の標準エラーはその場で端末へ流す。
        result = subprocess.run(command, stdout=subprocess.PIPE, text=True, timeout=180)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('音声認識の待ち時間が180秒を超えました。動作は開始しません。') from exc
    if result.returncode:
        raise ValueError('音声認識に失敗しました。表示されたモデル・マイクのエラーを確認してください。')
    return json.loads(result.stdout)['text']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(parser)
    parser.add_argument('--project-root', type=Path, required=True)
    args = parser.parse_args()
    try:
        if not 0 < args.seconds <= 30 or not 0 <= args.countdown <= 10:
            raise ValueError('録音は0秒超〜30秒、カウントダウンは0〜10秒です。')
        with redirect_stdout(sys.stderr):
            text = transcribe(args)
        print(json.dumps({'text': text}, ensure_ascii=False))
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
