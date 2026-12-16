"""Pythonを別プロセスで起動。同時実行は1件、ログはMCPの標準出力と分離。"""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading
import time
import uuid


class Jobs:
    def __init__(self, routes, python, timeout=150):
        self.routes, self.python, self.timeout = routes, python, timeout
        self.directory = Path(tempfile.mkdtemp(prefix='go2_mcp_'))
        self.entries = {}
        self.environment = {}
        self.lock = threading.RLock()

    def event(self, message):
        address=self.environment.get('GO2_PRESENTATION_SOCKET')
        if address:
            from make_code.presentation_events import publish
            publish('event',socket_path=address,message=message)

    def active(self):
        return next((job for job, entry in self.entries.items() if entry['process'].poll() is None), None)

    def start(self, route):
        with self.lock:
            if self.active():
                raise ValueError('別の機能が実行中です。stop後、終了を確認してください。')
            job = uuid.uuid4().hex[:12]
            args = self.routes.launch(route, self.directory/f'{job}.json')
            env = os.environ.copy()
            env.update(self.environment)
            sdk = self.routes.root/'vendor/unitree_sdk2_python'
            env['PYTHONPATH'] = os.pathsep.join([str(sdk), env.get('PYTHONPATH', '')])
            env['PYTHONUNBUFFERED'] = '1'
            log = self.directory/f'{job}.log'
            with log.open('wb') as output:
                process = subprocess.Popen([self.python, *args], cwd=self.routes.root, env=env,
                                           stdin=subprocess.DEVNULL, stdout=output,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            timer = threading.Timer(self.timeout, lambda: self.stop(job, 'timeout'))
            timer.daemon = True
            self.entries[job] = {'process': process, 'log': log, 'timer': timer,
                                 'started': time.monotonic(), 'stop_reason': None,
                                 'command': [self.python, *args]}
            timer.start()
            self.event('プログラムの実行開始：'+Path(args[0]).name)
            return self.status(job)

    def status(self, job):
        with self.lock:
            if job not in self.entries:
                raise ValueError('このMCPサーバーのjob_idではありません。')
            entry = self.entries[job]
            code = entry['process'].poll()
            if code is not None:
                entry['timer'].cancel()
                if not entry.get('reported'):
                    self.event(f'プログラム終了：終了コード {code}')
                    entry['reported']=True
            with entry['log'].open('rb') as log:
                log.seek(0, 2)
                truncated = log.tell() > 16000
                log.seek(max(0, log.tell()-16000))
                output = log.read().decode('utf-8', errors='replace')
            return {'job_id': job, 'status': 'running' if code is None else 'exited',
                    'exit_code': code, 'mode': self.routes.mode, 'command': entry['command'],
                    'stop_requested': entry['stop_reason'], 'output_tail': output,
                    'output_truncated': truncated, 'physical_stop_verified': False,
                    'feedback': [line.removeprefix('[Go2] ') for line in output.splitlines() if line.startswith('[Go2] ')],
                    'note': 'exitedはPythonの終了。実機の到達・停止保証ではありません。'}

    def stop(self, job=None, reason='user'):
        with self.lock:
            job = job or self.active()
            if job is None:
                return {'status': 'idle', 'physical_stop_verified': False}
            if job not in self.entries:
                raise ValueError('job_idが見つかりません。')
            entry = self.entries[job]
            if entry['process'].poll() is None and entry['stop_reason'] is None:
                entry['stop_reason'] = reason
                try:
                    os.killpg(entry['process'].pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
            return self.status(job)

    def close(self):
        # 切断時も子のfinallyによる停止処理を要求する。強制終了はしない。
        with self.lock:
            job = self.active()
            if job:
                self.stop(job, 'server_shutdown')
                try:
                    self.entries[job]['process'].wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass  # 停止保証に見せず、ログとプロセスは残す
