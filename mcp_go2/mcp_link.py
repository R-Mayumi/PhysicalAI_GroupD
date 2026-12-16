"""MCP接続を子Pythonの終了まで維持。接続中断時はサーバーの終了処理へ渡す。"""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import sys
import time
from mcp import Client
from mcp.client.stdio import StdioServerParameters


@asynccontextmanager
async def connection(args):
    command = [str(Path(__file__).with_name('server.py')), '--project-root', str(args.project_root),
               '--mode', args.mode, '--robot-python', args.robot_python,
               '--job-timeout', str(args.job_timeout)]
    if getattr(args,'with_services',False):
        command += ['--with-services','--dashboard-port',str(args.dashboard_port),
                    '--owner-far-m',str(args.owner_far_m),'--owner-near-m',str(args.owner_near_m),
                    '--owner-hold-s',str(args.owner_hold_s)]
    for flag, key in (('--state-policy', 'state_policy'), ('--log-dir', 'log_dir')):
        value = getattr(args, key, None)
        if value:
            command += [flag, str(value.expanduser().resolve())]
    if getattr(args, 'perception_python', None):
        command += ['--perception-python', args.perception_python]
    if getattr(args, 'mode3_config', None):
        command += ['--mode3-config', str(args.mode3_config.expanduser().resolve())]
    if args.net_if:
        command += ['--net-if', args.net_if]
    if args.lidar_calibration:
        command += ['--lidar-calibration', str(args.lidar_calibration.resolve())]
    error = None
    async with Client(StdioServerParameters(command=sys.executable, args=command)) as client:
        try:
            yield client
        except (Exception, asyncio.CancelledError) as exc:
            # 検査エラーをMCPの終了処理へ投げず、接続を正常に閉じてから再送出。
            error = exc
    if error is not None:
        raise error


def data(reply):
    if reply.is_error:
        raise ValueError('MCP呼び出しに失敗しました：' + ' '.join(getattr(item, 'text', '') for item in reply.content))
    if not isinstance(reply.structured_content, dict):
        raise ValueError('MCPから構造化された結果を受け取れませんでした。')
    return reply.structured_content


async def execute(client, name, arguments, timeout, *, progress=None):
    job = data(await client.call_tool(name, arguments))
    started = time.monotonic()
    end = started + timeout + 10
    next_notice = started + 5
    shown = set()

    def feedback():
        if progress:
            for message in job.get('feedback', []):
                if isinstance(message, str) and message not in shown:
                    progress(message)
                    shown.add(message)

    try:
        feedback()
        while job.get('status') == 'running':
            now = time.monotonic()
            if now >= end:
                await client.call_tool('stop', {})
                raise ValueError('子Pythonの終了を確認できません。停止要求を送りました。')
            if progress and now >= next_notice:
                progress(f'実行中：開始から {int(now - started)} 秒経過しています…')
                next_notice = now + 5
            await asyncio.sleep(.1)
            job = data(await client.call_tool('job_status', {'job_id': job['job_id']}))
            feedback()
    except asyncio.CancelledError:
        # Ctrl+Cでも、接続を閉じる前に中断を要求する。
        await client.call_tool('stop', {})
        raise
    return job
