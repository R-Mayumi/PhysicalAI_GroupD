"""音声認識→AIの指示解釈→検査→MCP→各Python。Whisper/OllamaとOpenRouterを切替。既定mock。"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time
from contextlib import asynccontextmanager
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from make_code.presentation_events import publish
from jsonschema.exceptions import ValidationError
from mcp.shared.exceptions import MCPError
from mcp_link import connection, execute
from ollama_tools import choose_tool
from speech_input import add_input_arguments, legacy, read_text
from tool_policy import destinations, tool_definitions
from routes import finite
from openrouter_api import choose_tool as choose_remote, settings as remote_settings, DEFAULT_CHAT
from python_runtime import executable_path


def progress(message):
    print(message, file=sys.stderr, flush=True)


def describe_tool(name, arguments):
    if name == 'action':
        labels = {'forward':'前進', 'backward':'後退', 'left':'左旋回', 'right':'右旋回',
                  'stand':'立ち上がる', 'sit':'伏せる', 'sit_down':'お座り',
                  'shake_hand':'お手', 'wait':'待機', 'inspect_surroundings':'周囲を確認する', 'stop':'停止'}
        return labels.get(arguments.get('name'), arguments.get('name', name))
    if name == 'goto_location':
        return f'目的地「{arguments["location"]}」へ移動'
    if name == 'goto_pose':
        return f'座標へ移動（x={arguments["x"]} m、y={arguments["y"]} m、向き={arguments.get("yaw", 0)} rad）'
    if name == 'start_feature':
        labels = {'camera_view':'カメラ映像を表示', 'camera_check':'カメラを確認',
                  'hand_detect':'手を認識', 'hand_turn':'手の方向へ旋回',
                  'hand_follow':'手に追従', 'pose_check':'現在位置を確認'}
        return labels.get(arguments.get('name'), arguments.get('name', name))
    return '停止' if name == 'stop' else name


@asynccontextmanager
async def use_client(args, existing):
    if existing is not None:
        yield existing
    else:
        async with connection(args) as client:
            yield client


async def run(args, client=None):
    started = time.perf_counter()
    requested_model = args.model
    progress('Go2 音声操作')
    progress('実行モード：実機（Go2へ指令を送ります）' if args.mode == 'real'
             else '実行モード：模擬（Go2は動きません）')
    if args.text is None:
        progress('音声認識：OpenRouter' if args.speech_engine == 'openrouter' else '音声認識：Whisper（PC内）')
        if args.voice:
            progress(f'録音設定：開始まで {args.countdown} 秒、録音 {args.seconds:g} 秒')
    progress('指示解釈：OpenRouter' if args.interpreter == 'openrouter' else '指示解釈：Ollama（PC内）')
    text = await asyncio.to_thread(read_text, args)
    input_seconds = time.perf_counter() - started
    publish('transcript',socket_path=getattr(args,'presentation_socket',None),text=text,
            source='文字入力' if args.text is not None else ('OpenRouter音声' if getattr(args,'speech_engine','whisper')=='openrouter' else 'Whisper'))
    print('認識した指示：'+text, file=sys.stderr, flush=True)
    # 停止はOllamaを待たない。否定・質問等の既存検査も維持する。
    stopped = legacy(args.project_root).precheck_text(text)
    progress('実行の準備をしています…')
    async with use_client(args,client) as client:
        definitions = tool_definitions((await client.list_tools()).tools)
        interpretation_started = time.perf_counter()
        if stopped is not None:
            progress('停止指示を受け付けました。指示解釈を待たずに停止を要求します。')
            name, arguments = 'stop', {}
        else:
            locations = destinations(args.project_root)
            if args.interpreter == 'openrouter':
                progress('OpenRouterで指示を解釈中…')
                requested_model = args.openrouter_chat_model or remote_settings(args.project_root).get('OPENROUTER_CHAT_MODEL') or DEFAULT_CHAT
                name, arguments = await asyncio.to_thread(
                    choose_remote, text, definitions, args.project_root, locations,
                    requested_model, args.openrouter_timeout)
            else:
                progress('Ollamaで指示を解釈中…')
                name, arguments = await asyncio.to_thread(
                    choose_tool, text, definitions, args.project_root, locations,
                    args.model, args.ollama_url, args.ollama_timeout)
        interpretation_seconds = 0.0 if stopped is not None else time.perf_counter() - interpretation_started
        label = describe_tool(name, arguments)
        publish('intent',socket_path=getattr(args,'presentation_socket',None),label=label,dry_run=args.mode!='real')
        progress('解釈した指示：'+label)
        progress('Go2への実行要求を送っています…' if args.mode == 'real' else '模擬実行中…')
        execution_started = time.perf_counter()
        job = await execute(client, name, arguments, args.job_timeout, progress=progress)
        execution_seconds = time.perf_counter() - execution_started
    if job.get('exit_code') == 0:
        summary = ('模擬実行が完了しました。Go2は動かしていません。' if args.mode == 'mock' else
                   '処理が完了しました。実際の到達・姿勢完成はGo2の状態とログで確認してください。')
    else:
        summary = '処理が失敗または中断しました。上の実行状況とログを確認してください。'
    progress(summary)
    return {'version': '0.7.0', 'text': text, 'tool': name, 'arguments': arguments,
            'input_source': 'text' if args.text is not None else args.speech_engine,
            'interpreter': 'stop_override' if stopped is not None else args.interpreter,
            'model_requested': None if stopped is not None else requested_model,
            'mcp_used': True, 'job': job,
            'timings': {'input_seconds': input_seconds, 'interpretation_seconds': interpretation_seconds,
                        'execution_seconds': execution_seconds, 'total_seconds': time.perf_counter()-started}, 'feedback': job.get('feedback', []),
            'summary': summary}


def parser(require_input=True):
    p = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(p,required=require_input)
    p.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--robot-python', default=sys.executable, help='Whisper/ROS/SDKが入った既存Python')
    p.add_argument('--mode', choices=['mock', 'real'], default='mock', help='mock：模擬（既定）、real：実機へ送信')
    p.add_argument('--interpreter', choices=['ollama', 'openrouter'], default='ollama')
    p.add_argument('--openrouter-chat-model', help='OpenRouterのTool Calling対応モデルID')
    p.add_argument('--model', default='qwen2.5:3b')
    p.add_argument('--ollama-url', default='http://127.0.0.1:11434/api/chat')
    p.add_argument('--ollama-timeout', type=float, default=120)
    p.add_argument('--job-timeout', type=float, default=150)
    p.add_argument('--net-if')
    p.add_argument('--perception-python', help='距離監視等のPython環境。目的地移動自体では使用しません')
    p.add_argument('--mode3-config', type=Path, help='互換用。目的地移動では使用しません')
    p.add_argument('--state-policy', type=Path)
    p.add_argument('--log-dir', type=Path)
    p.add_argument('--lidar-calibration', type=Path)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.project_root = args.project_root.expanduser().resolve()
        if args.perception_python:
            args.perception_python = executable_path(args.perception_python)
        args.robot_python = executable_path(args.robot_python)
        if not 0 < finite(args.seconds) <= 30 or not 0 <= args.countdown <= 10:
            raise ValueError('録音時間またはカウントダウンが範囲外です。')
        if not 0 < finite(args.ollama_timeout) <= 600 or not 1 <= finite(args.job_timeout) <= 600:
            raise ValueError('Ollama待ちは0秒超〜600秒、処理期限は1〜600秒です。')
        if not 0 < finite(args.openrouter_timeout) <= 120:
            raise ValueError('OpenRouterの待ち時間は0秒超〜120秒です。')
        result = asyncio.run(run(args))
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result['job'].get('exit_code') == 0 else 1
    except KeyboardInterrupt:
        print('中断しました。実機の停止到達は確認していません。', file=sys.stderr)
        return 130
    except (ValueError, RuntimeError, OSError, ImportError, ValidationError, MCPError, ExceptionGroup) as exc:
        print(json.dumps({'status': 'rejected', 'error': str(exc), 'physical_stop_verified': False}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
