"""goto.pyだけを1ジョブとして起動・終了する。走行本体は元コードを利用。"""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from navigation_targets import validate_destination


def command(args):
    root = args.project_root.resolve()
    validate_destination(root, args.location)
    goto = root/'make_code/navigation/goto.py'
    if not goto.is_file():
        raise ValueError('goto.pyが必要です。')
    connection = ['--net-if', args.net_if] if args.net_if else []
    return [sys.executable, str(goto), *connection, args.location]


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
    from make_code.presentation_events import publish
    publish('event',message=message)


def run(args, cancelled=None):
    cancelled = cancelled or threading.Event()
    root = args.project_root.resolve()
    navigation = command(args)
    if args.mode == 'mock':
        return {'simulated':True, 'target_script':navigation[1], 'arguments':navigation[2:],
                'commands':[navigation], 'perception_started':False, 'hardware_executed':False}, 0
    directory = Path(args.log_dir or root/'logs/mcp_navigation').expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix='navigation_', dir=directory))
    result = {'status':'failed', 'location':args.location, 'session_directory':str(session),
              'goto_log':str(session/'goto.log'), 'perception_started':False,
              'physical_stop_verified':False, 'goto_started':False}
    goto = None
    try:
        with (session/'goto.log').open('wb') as nav_log:
            env = os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
            if cancelled.is_set():
                raise InterruptedError('中断を受け付けました。移動は開始していません。')
            notify(f'目的地「{args.location}」への移動指令を開始します。')
            from make_code.presentation_events import publish
            publish('function',function='goto.py')
            goto = subprocess.Popen(navigation, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                    stdout=nav_log, stderr=subprocess.STDOUT, start_new_session=True)
            result['goto_started'] = True
            while True:
                if cancelled.is_set():
                    raise InterruptedError('中断を受け付けました。移動に終了を要求します。')
                code = goto.poll()
                if code is not None:
                    result['goto_exit_code'] = code
                    if code:
                        raise RuntimeError(f'goto.pyが終了コード{code}で終了しました。goto.logを確認してください。')
                    result['status'] = 'navigation_reported_success'
                    notify('goto.pyが到着成功を報告しました。')
                    break
                cancelled.wait(.05)
    except (OSError, RuntimeError, ValueError) as exc:
        result['error'] = str(exc)
        if isinstance(exc, InterruptedError):
            result['status'] = 'interrupted'
        notify(str(exc))
    finally:
        # 元goto.pyのfinally/navigation-stop処理を通す。
        result['goto_exit_code'] = terminate(goto, args.stop_grace)
        result['children_exited'] = goto is None or goto.poll() is not None
        result['forced_termination'] = {'goto': result['goto_exit_code'] in (-signal.SIGTERM,-signal.SIGKILL)}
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
    parser.add_argument('--perception-python', help='距離監視等のPython環境。目的地移動自体では使用しません')
    parser.add_argument('--mode3-config', type=Path, help='互換用。目的地移動では使用しません')
    parser.add_argument('--log-dir', type=Path)
    parser.add_argument('--startup-timeout', type=float, default=45, help='互換用。目的地移動では使用しません')
    parser.add_argument('--stop-grace', type=float, default=8)
    parser.add_argument('--perception-stop-grace', type=float, default=25, help='互換用。目的地移動では使用しません')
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
