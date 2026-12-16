"""音声認識→AIの指示解釈→検査→MCP→各Python。Whisper/OllamaとOpenRouterを切替。既定mock。"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time
from jsonschema.exceptions import ValidationError
from mcp.shared.exceptions import MCPError
from mcp_link import connection, execute
from ollama_tools import choose_tool
from speech_input import add_input_arguments, legacy, read_text
from tool_policy import destinations, tool_definitions
from routes import finite
from openrouter_api import choose_tool as choose_remote, settings as remote_settings, DEFAULT_CHAT


async def run(args):
    started = time.perf_counter()
    requested_model = args.model
    text = await asyncio.to_thread(read_text, args)
    input_seconds = time.perf_counter() - started
    print('認識した指示：'+text, file=sys.stderr, flush=True)
    # 停止はOllamaを待たない。否定・質問等の既存検査も維持する。
    stopped = legacy(args.project_root).precheck_text(text)
    async with connection(args) as client:
        definitions = tool_definitions((await client.list_tools()).tools)
        interpretation_started = time.perf_counter()
        if stopped is not None:
            name, arguments = 'stop', {}
        else:
            locations = destinations(args.project_root)
            if args.interpreter == 'openrouter':
                requested_model = args.openrouter_chat_model or remote_settings(args.project_root).get('OPENROUTER_CHAT_MODEL') or DEFAULT_CHAT
                name, arguments = await asyncio.to_thread(
                    choose_remote, text, definitions, args.project_root, locations,
                    requested_model, args.openrouter_timeout)
            else:
                name, arguments = await asyncio.to_thread(
                    choose_tool, text, definitions, args.project_root, locations,
                    args.model, args.ollama_url, args.ollama_timeout)
        interpretation_seconds = 0.0 if stopped is not None else time.perf_counter() - interpretation_started
        print('選択したツール：'+json.dumps({'name': name, 'arguments': arguments}, ensure_ascii=False),
              file=sys.stderr, flush=True)
        execution_started = time.perf_counter()
        job = await execute(client, name, arguments, args.job_timeout)
        execution_seconds = time.perf_counter() - execution_started
    return {'version': '0.7.0', 'text': text, 'tool': name, 'arguments': arguments,
            'input_source': 'text' if args.text is not None else args.speech_engine,
            'interpreter': 'stop_override' if stopped is not None else args.interpreter,
            'model_requested': None if stopped is not None else requested_model,
            'mcp_used': True, 'job': job,
            'timings': {'input_seconds': input_seconds, 'interpretation_seconds': interpretation_seconds,
                        'execution_seconds': execution_seconds, 'total_seconds': time.perf_counter()-started}, 'feedback': job.get('feedback', []),
            'summary': ('Pythonが正常終了しました。実際の到達・姿勢完成は実機とログで確認してください。'
                        if job.get('exit_code') == 0 else 'Pythonが失敗または中断しました。ログを確認してください。')}


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(p)
    p.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--robot-python', default=sys.executable, help='Whisper/ROS/SDKが入った既存Python')
    p.add_argument('--mode', choices=['mock', 'real'], default='mock')
    p.add_argument('--interpreter', choices=['ollama', 'openrouter'], default='ollama')
    p.add_argument('--openrouter-chat-model', help='OpenRouterのTool Calling対応モデルID')
    p.add_argument('--model', default='qwen2.5:3b')
    p.add_argument('--ollama-url', default='http://127.0.0.1:11434/api/chat')
    p.add_argument('--ollama-timeout', type=float, default=120)
    p.add_argument('--job-timeout', type=float, default=150)
    p.add_argument('--net-if')
    p.add_argument('--perception-python', help='Mode 3の依存が入ったPython。省略時はrobot-python')
    p.add_argument('--mode3-config', type=Path)
    p.add_argument('--state-policy', type=Path)
    p.add_argument('--log-dir', type=Path)
    p.add_argument('--lidar-calibration', type=Path)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.project_root = args.project_root.expanduser().resolve()
        if args.perception_python and '/' in args.perception_python:
            args.perception_python = str(Path(args.perception_python).expanduser().resolve())
        if '/' in args.robot_python:
            args.robot_python = str(Path(args.robot_python).expanduser().resolve())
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
