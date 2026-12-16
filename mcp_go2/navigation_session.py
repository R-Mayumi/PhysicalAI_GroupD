"""goto.pyとMode 3を1ジョブとして起動・終了する。認識・走行本体は元コードを利用。"""
import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time

from navigation_targets import validate_destination


def commands(args, status_file):
    root = args.project_root.resolve()
    validate_destination(root, args.location)
    goto = root/'make_code/navigation/goto.py'
    mode3 = root/'make_code/perception/mode3.py'
    if not goto.is_file() or not mode3.is_file():
        raise ValueError('goto.pyとmode3.pyの両方が必要です。')
    connection = ['--net-if', args.net_if] if args.net_if else []
    perception = [args.perception_python or sys.executable, str(mode3), *connection,
                  '--status-file', str(status_file)]
    if args.mode3_config:
        perception += ['--config', str(args.mode3_config.expanduser().resolve())]
    # 元のMode3はroot/.envとperception/.envの両方を読む。キーをコマンドへ入れない。
    navigation = [sys.executable, str(goto), *connection, args.location]
    return perception, navigation


def healthy(path, process):
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
        ready, expires = record['ready_at'], record['expires_at']
        now = time.monotonic()
        return (record['pid'] == process.pid and type(ready) in (int,float)
                and type(expires) in (int,float) and math.isfinite(ready) and math.isfinite(expires)
                and ready <= now < expires)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def terminate(process, grace):
    """中断を要求して待つ。届かなければ終了させるが、物理停止とは扱わない。"""
    if process is None:
        return None
    for sig, wait in ((signal.SIGINT,grace), (signal.SIGTERM,2), (signal.SIGKILL,2)):
        if process.poll() is not None:
            return process.returncode
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            pass
        try:
            return process.wait(timeout=wait)
        except subprocess.TimeoutExpired:
            continue
    return process.poll()


def notify(message):
    print('[Go2] '+message, file=sys.stderr, flush=True)


def run(args, cancelled=None):
    cancelled = cancelled or threading.Event()
    root = args.project_root.resolve()
    if args.mode == 'mock':
        perception, navigation = commands(args, root/'logs/mcp_navigation/SESSION/mode3_health.json')
        return {'simulated':True, 'target_script':navigation[1], 'arguments':navigation[2:],
                'companion_script':perception[1], 'commands':[perception,navigation],
                'start_condition':'mode3_first_valid_inference', 'hardware_executed':False}, 0
    directory = Path(args.log_dir or root/'logs/mcp_navigation').expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix='navigation_', dir=directory))
    status_file = session/'mode3_health.json'
    perception, navigation = commands(args, status_file)
    result = {'status':'failed', 'location':args.location, 'session_directory':str(session),
              'mode3_log':str(session/'mode3.log'), 'goto_log':str(session/'goto.log'),
              'physical_stop_verified':False, 'goto_started':False}
    mode3, goto = None, None
    try:
        with ExitStack() as stack:
            env = os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
            mode_log = stack.enter_context((session/'mode3.log').open('wb'))
            nav_log = stack.enter_context((session/'goto.log').open('wb'))
            notify('Mode 3の環境認識を開始します。認識開始を確認してから移動します。')
            mode3 = subprocess.Popen(perception, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                     stdout=mode_log, stderr=subprocess.STDOUT, start_new_session=True)
            deadline = time.monotonic() + args.startup_timeout
            while not cancelled.is_set():
                if mode3.poll() is not None:
                    raise RuntimeError('Mode 3が終了したため、移動を開始しません。mode3.logを確認してください。')
                if healthy(status_file, mode3):
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError('Mode 3の有効な認識を期限内に確認できません。移動は開始しません。')
                cancelled.wait(.05)
            if cancelled.is_set():
                raise InterruptedError('中断を受け付けました。移動は開始していません。')
            notify(f'Mode 3の認識を確認しました。「{args.location}」への移動指令を開始します。')
            # 起動直前にも、終了・認識期限を再確認する。
            if mode3.poll() is not None or not healthy(status_file, mode3):
                raise RuntimeError('Mode 3の認識が継続していないため移動を開始しません。')
            goto = subprocess.Popen(navigation, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                    stdout=nav_log, stderr=subprocess.STDOUT, start_new_session=True)
            result['goto_started'] = True
            while True:
                if cancelled.is_set():
                    raise InterruptedError('中断を受け付けました。移動とMode 3に終了を要求します。')
                if mode3.poll() is not None or not healthy(status_file, mode3):
                    raise RuntimeError('Mode 3が終了、または認識更新が途切れたため、移動を中断します。')
                code = goto.poll()
                if code is not None:
                    result['goto_exit_code'] = code
                    if code:
                        raise RuntimeError(f'goto.pyが終了コード{code}で終了しました。goto.logを確認してください。')
                    result['status'] = 'navigation_reported_success'
                    notify('goto.pyが到着成功を報告しました。Mode 3を終了します。')
                    break
                cancelled.wait(.05)
    except (OSError, RuntimeError, ValueError) as exc:
        result['error'] = str(exc)
        if isinstance(exc, InterruptedError):
            result['status'] = 'interrupted'
        notify(str(exc))
    finally:
        # 移動の停止要求を先に行う。元goto.pyのfinally/navigation-stop処理を通す。
        result['goto_exit_code'] = terminate(goto, args.stop_grace)
        result['mode3_exit_code'] = terminate(mode3, args.perception_stop_grace)
        result['children_exited'] = all(child is None or child.poll() is not None for child in (goto,mode3))
        result['forced_termination'] = {name: result[name+'_exit_code'] in (-signal.SIGTERM,-signal.SIGKILL)
                                        for name in ('goto','mode3')}
        if not result['children_exited']:
            result['status'] = 'cleanup_incomplete'
            result['error'] = '子プロセスの終了を確認できません。実機とログを確認してください。'
    code = 0 if result['status'] == 'navigation_reported_success' else 130 if result['status'] == 'interrupted' else 1
    return result, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, required=True)
    parser.add_argument('--location', required=True)
    parser.add_argument('--mode', choices=['mock','real'], default='mock')
    parser.add_argument('--net-if')
    parser.add_argument('--perception-python')
    parser.add_argument('--mode3-config', type=Path)
    parser.add_argument('--log-dir', type=Path)
    parser.add_argument('--startup-timeout', type=float, default=45)
    parser.add_argument('--stop-grace', type=float, default=8)
    parser.add_argument('--perception-stop-grace', type=float, default=25)
    args = parser.parse_args()
    if any(not math.isfinite(v) or v <= 0 for v in (args.startup_timeout,args.stop_grace,args.perception_stop_grace)):
        parser.error('待ち時間は有限の正数で指定してください。')
    cancelled = threading.Event()
    previous = {sig:signal.signal(sig,lambda *_: cancelled.set()) for sig in (signal.SIGINT,signal.SIGTERM)}
    try:
        result, code = run(args,cancelled)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
        return code
    except (OSError, ValueError) as exc:
        print(json.dumps({'status':'rejected','error':str(exc),'physical_stop_verified':False},ensure_ascii=False))
        return 1
    finally:
        for sig, handler in previous.items():
            signal.signal(sig,handler)


if __name__ == '__main__':
    raise SystemExit(main())
