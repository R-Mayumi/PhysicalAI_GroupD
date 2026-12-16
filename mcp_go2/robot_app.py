"""GUI・「ここだよ」監視・MCPを保ったまま、指示を繰り返し受け付ける入口。"""
import asyncio
import copy
import json
from pathlib import Path
import sys
from python_runtime import executable_path
import time

import voice_client
from mcp_link import connection, data
from make_code.presentation_events import publish


async def read_command(prompt):
    """POSIXの入力待ち。Ctrl+Cで閉じられない入力スレッドを残さない。"""
    loop=asyncio.get_running_loop()
    future=loop.create_future()
    print(prompt,end='',file=sys.stderr,flush=True)
    def ready():
        if future.done():
            return
        line=sys.stdin.readline()
        if line:
            future.set_result(line.rstrip('\n'))
        else:
            future.set_exception(EOFError())
    descriptor=sys.stdin.fileno()
    loop.add_reader(descriptor,ready)
    try:
        return await future
    finally:
        loop.remove_reader(descriptor)


async def finish_motion(client):
    status=data(await client.call_tool('runtime_status',{}))
    job=status.get('foreground_job')
    if not job:
        return
    await client.call_tool('stop',{})
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        result=data(await client.call_tool('job_status',{'job_id':job}))
        if result['status']=='exited':
            return
        await asyncio.sleep(.1)
    print('動作プロセスの終了を確認できません。実機とログを確認してください。',file=sys.stderr)


async def run_app(args):
    args.with_services=True
    async with connection(args) as client:
        status=data(await client.call_tool('runtime_status',{}))
        args.presentation_socket=status['events_socket']
        print('状態表示を開く → '+status['url'],file=sys.stderr,flush=True)
        print('このアプリの起動中は「ここだよ」監視を維持します。qで終了、実行中の中断はCtrl+Cです。',file=sys.stderr)
        initial=args.text
        keyboard=args.keyboard or initial is not None
        if not keyboard and args.audio_file is None:
            args.voice=True
        try:
            while True:
                current=copy.copy(args)
                if initial is not None:
                    command,initial=initial,None
                else:
                    prompt='指示を入力（qで終了）> ' if keyboard else 'Enterで録音・認識（qで終了）> '
                    try:
                        command=await read_command(prompt)
                    except EOFError:
                        break
                if command.strip().lower()=='q':
                    break
                if keyboard:
                    if not command.strip():
                        continue
                    current.text,current.voice,current.audio_file=command,False,None
                else:
                    current.text=None
                try:
                    result=await voice_client.run(current,client)
                    print(json.dumps(result,ensure_ascii=False,allow_nan=False),flush=True)
                except (ValueError,RuntimeError,OSError,ImportError,voice_client.ValidationError,voice_client.MCPError) as exc:
                    message='指示を実行できませんでした：'+str(exc)
                    publish('event',socket_path=args.presentation_socket,message=message)
                    print(message,file=sys.stderr,flush=True)
        finally:
            await finish_motion(client)


def parser():
    result=voice_client.parser(require_input=False)
    result.description=__doc__
    result.add_argument('--keyboard',action='store_true',help='音声の代わりに文字を繰り返し入力')
    result.add_argument('--dashboard-port',type=int,default=8765)
    result.add_argument('--owner-far-m',type=float,default=3)
    result.add_argument('--owner-near-m',type=float,default=2)
    result.add_argument('--owner-hold-s',type=float,default=5)
    return result


def main(argv=None):
    args=parser().parse_args(argv)
    args.project_root=args.project_root.expanduser().resolve()
    for key in ('robot_python','perception_python'):
        value=getattr(args,key,None)
        if value and '/' in value:
            setattr(args,key,executable_path(value))
    try:
        if args.keyboard and (args.voice or args.audio_file):
            raise ValueError('--keyboardと音声入力は同時指定できません。')
        if not 0 < voice_client.finite(args.seconds) <= 30 or not 0 <= args.countdown <= 10:
            raise ValueError('録音は0秒超〜30秒、準備時間は0〜10秒です。')
        if not 1 <= voice_client.finite(args.job_timeout) <= 600 or not 0 < voice_client.finite(args.ollama_timeout) <= 600:
            raise ValueError('処理の待ち時間が範囲外です。')
        if hasattr(args,'openrouter_timeout') and not 0 < voice_client.finite(args.openrouter_timeout) <= 120:
            raise ValueError('OpenRouterの待ち時間は0秒超〜120秒です。')
        asyncio.run(run_app(args))
        return 0
    except KeyboardInterrupt:
        print('アプリを終了しました。実機の停止は機体でも確認してください。',file=sys.stderr)
        return 130
    except (ValueError,RuntimeError,OSError,ImportError,voice_client.MCPError,ExceptionGroup) as exc:
        print('アプリを起動・継続できません：'+str(exc),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
