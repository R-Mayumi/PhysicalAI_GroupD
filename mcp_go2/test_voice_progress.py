"""録音案内の即時表示と、実行状況の通知を実機・有料APIなしで検査する。"""
import asyncio
import json
from pathlib import Path
import select
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

import mcp_link

HERE = Path(__file__).resolve().parent


class RecordingOutputTests(unittest.TestCase):
    def test_countdown_is_visible_before_speech_child_finishes(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            acknowledged = folder/'displayed'
            child = folder/'speech_child.py'
            child.write_text(f'''
import json
from pathlib import Path
import sys
import time
print('録音まであと 3 秒', file=sys.stderr, flush=True)
end = time.monotonic() + 10
while not Path({str(acknowledged)!r}).exists():
    if time.monotonic() >= end:
        raise SystemExit(2)
    time.sleep(.01)
print(json.dumps({{'text':'前に進んで'}}, ensure_ascii=False))
''')
            program = '''
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
import speech_input
speech_input.__file__ = sys.argv[2]
args = SimpleNamespace(text=None, robot_python=sys.executable, project_root=Path(sys.argv[3]),
    whisper_model='auto', seconds=5, countdown=3, audio_file=None, device=None)
print(json.dumps({'text':speech_input.read_text(args)}, ensure_ascii=False))
'''
            process = subprocess.Popen(
                [sys.executable, '-u', '-c', program, str(HERE), str(child), str(folder)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                ready, _, _ = select.select([process.stderr], [], [], 5)
                self.assertTrue(ready, '録音案内が子プロセスの終了まで表示されていません')
                self.assertEqual(process.stderr.readline().strip(), '録音まであと 3 秒')
                self.assertIsNone(process.poll(), '子プロセスの終了前に表示する必要があります')
                acknowledged.touch()
                output, error = process.communicate(timeout=5)
                self.assertEqual(process.returncode, 0, error)
                self.assertEqual(json.loads(output), {'text':'前に進んで'})
            finally:
                acknowledged.touch()
                if process.poll() is None:
                    process.terminate()
                process.communicate(timeout=5)


class ExecutionProgressTests(unittest.IsolatedAsyncioTestCase):
    def reply(self, status, feedback):
        return SimpleNamespace(is_error=False, structured_content={
            'job_id':'test', 'status':status, 'feedback':feedback,
            'exit_code':0 if status == 'exited' else None})

    async def test_feedback_is_streamed_once_and_long_execution_shows_elapsed_time(self):
        client = SimpleNamespace(call_tool=AsyncMock(side_effect=[
            self.reply('running', ['実行を受け付けました。']),
            self.reply('running', ['実行を受け付けました。']),
            self.reply('running', ['実行を受け付けました。']),
            self.reply('exited', ['実行を受け付けました。', '処理が完了しました。'])]))
        clock = [0.0]

        async def sleep(seconds):
            clock[0] += 3

        messages = []
        with patch.object(mcp_link, 'time', SimpleNamespace(monotonic=lambda: clock[0])), \
                patch.object(mcp_link.asyncio, 'sleep', side_effect=sleep):
            result = await mcp_link.execute(client, 'action', {'name':'stand'}, 30, progress=messages.append)
        self.assertEqual(result['exit_code'], 0)
        self.assertEqual(messages.count('実行を受け付けました。'), 1)
        self.assertEqual(messages[-1], '処理が完了しました。')
        self.assertTrue(any('秒経過' in message for message in messages))

    async def test_progress_does_not_bypass_execution_deadline(self):
        client = SimpleNamespace(call_tool=AsyncMock(return_value=self.reply('running', [])))
        clock = [0.0]

        async def sleep(seconds):
            clock[0] += 20

        with patch.object(mcp_link, 'time', SimpleNamespace(monotonic=lambda: clock[0])), \
                patch.object(mcp_link.asyncio, 'sleep', side_effect=sleep):
            with self.assertRaisesRegex(ValueError, '停止要求'):
                await mcp_link.execute(client, 'action', {'name':'stand'}, 1, progress=lambda message: None)
        client.call_tool.assert_awaited_with('stop', {})


if __name__ == '__main__':
    unittest.main()
