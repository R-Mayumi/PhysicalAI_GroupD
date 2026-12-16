"""AIなしでもMCP通信を試せる確認用クライアント。既定mock。"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from mcp_link import connection, execute


async def run(args):
    async with connection(args) as client:
        if args.tool == 'list':
            return (await client.list_tools()).model_dump(mode='json')
        return await execute(client, args.tool, json.loads(args.arguments), args.job_timeout)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool', choices=['list', 'action', 'goto_location', 'goto_pose', 'start_feature'])
    parser.add_argument('arguments', nargs='?', default='{}', help='ツールの引数JSON')
    parser.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--mode', choices=['mock', 'real'], default='mock')
    parser.add_argument('--robot-python', default=sys.executable)
    parser.add_argument('--net-if')
    parser.add_argument('--lidar-calibration', type=Path)
    parser.add_argument('--job-timeout', type=float, default=150)
    args = parser.parse_args()
    try:
        if not 1 <= args.job_timeout <= 600:
            raise ValueError('処理期限は1〜600秒です。')
        result = asyncio.run(run(args))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result.get('exit_code') in (None, 0) else 1)
    except KeyboardInterrupt:
        raise SystemExit(130)
    except (ValueError, ExceptionGroup) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
