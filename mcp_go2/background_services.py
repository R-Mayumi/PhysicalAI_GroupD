"""MCPの寿命に合わせてGUIと離隔監視を維持。通常の動作ジョブとは別管理。"""
import json
import math
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import urllib.request
from python_runtime import perception_python

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from make_code.presentation_events import publish


def end_process(process, grace=12):
    if process is None:
        return
    for sig, duration in ((signal.SIGINT,grace),(signal.SIGTERM,2),(signal.SIGKILL,2)):
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid,sig)
        except ProcessLookupError:
            return
        try:
            process.wait(timeout=duration)
            return
        except subprocess.TimeoutExpired:
            pass


class BackgroundServices:
    def __init__(self, routes, python, jobs, *, port=8765, far_m=3, near_m=2, hold_s=5):
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError('GUIのポートは1〜65535です。')
        if not (0 < near_m < far_m < math.inf and 0 <= hold_s < math.inf):
            raise ValueError('離隔設定は0 < near < far、hold >= 0の有限値です。')
        self.routes,self.python,self.jobs = routes,python,jobs
        self.port,self.far_m,self.near_m,self.hold_s = port,far_m,near_m,hold_s
        self.temporary = tempfile.TemporaryDirectory(prefix='go2-runtime-',dir='/tmp')
        self.directory = Path(self.temporary.name)
        self.socket_path = self.directory/'events.sock'
        self.owner_health = self.directory/'owner.json'
        self.environment = {'GO2_PRESENTATION_SOCKET':str(self.socket_path),
                            'GO2_AUDIO_LOCK':str(self.directory/'audio.lock')}
        self.jobs.environment.update(self.environment)
        self.logs = routes.root/'logs/mcp_background'/uuid.uuid4().hex
        self.logs.mkdir(parents=True,exist_ok=True)
        self.gui,self.owner = None,None
        self.stopped = threading.Event()
        self.watcher = None
        self.motion_job = None

    def event(self, kind, **fields):
        publish(kind,socket_path=str(self.socket_path),**fields)

    def launch(self, command, name):
        env = os.environ.copy();env.update(self.environment)
        env['PYTHONUNBUFFERED']='1'
        env['PYTHONPATH']=os.pathsep.join([str(self.routes.root),str(self.routes.root/'vendor/unitree_sdk2_python'),env.get('PYTHONPATH','')])
        with (self.logs/(name+'.log')).open('wb') as log:
            return subprocess.Popen(command,cwd=self.routes.root,env=env,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,start_new_session=True)

    def start(self):
        command=[self.python,str(self.routes.root/'go2_presentation.py'),'--port',str(self.port),
                 '--event-socket',str(self.socket_path)]
        if self.routes.mode == 'mock':
            command+=['--demo']
        elif self.routes.net_if:
            command+=['--net-if',self.routes.net_if]
        self.gui=self.launch(command,'gui')
        deadline=time.monotonic()+15
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while True:
            if self.gui.poll() is not None or time.monotonic()>=deadline:
                raise RuntimeError(f'GUIを起動できません。{self.logs}/gui.logを確認してください。')
            try:
                with opener.open(f'http://127.0.0.1:{self.port}/state',timeout=.3) as response:
                    state=json.loads(response.read(65536))
                if state.get('session_id') == str(self.socket_path):
                    break
            except (OSError,ValueError):
                pass
            time.sleep(.05)
        if self.routes.mode == 'real':
            command=[perception_python(self.routes.root,self.routes.perception_python,self.python),str(self.routes.root/'go2_owner_call.py'),
                     '--far-m',str(self.far_m),'--near-m',str(self.near_m),'--hold-s',str(self.hold_s),
                     '--status-file',str(self.owner_health)]
            if self.routes.net_if:
                command+=['--net-if',self.routes.net_if]
            # 常駐側は音声通知のみ。移動の停止・再開はMCPの動作ジョブへ一元化する。
            self.owner=self.launch(command,'owner')
        self.watcher=threading.Thread(target=self.watch,daemon=True);self.watcher.start()

    def owner_status(self):
        if self.routes.mode=='mock':
            return {'state':'demo','label':'デモ監視（実機への送信なし）','ready':True,'uwb_fresh':False}
        if self.owner is None or self.owner.poll() is not None:
            return {'state':'failed','label':'監視停止','ready':False,'uwb_fresh':False}
        try:
            item=json.loads(self.owner_health.read_text(encoding='utf-8'))
            at=item['updated_at']
            alive=(item['pid']==self.owner.pid and type(at) in (int,float) and math.isfinite(at)
                   and 0 <= time.monotonic()-at < 1)
            fresh=alive and item.get('uwb_fresh') is True
        except (OSError,ValueError,KeyError,TypeError):
            alive,fresh=False,False
        return {'state':'ready' if fresh else 'waiting','label':'距離を監視中' if fresh else '距離受信・起動待ち',
                'ready':fresh,'uwb_fresh':fresh,'heartbeat':alive}

    def status(self):
        return {'enabled':True,'mode':self.routes.mode,'url':f'http://127.0.0.1:{self.port}/',
                'events_socket':str(self.socket_path),'owner':self.owner_status(),
                'gui_running':self.gui is not None and self.gui.poll() is None,
                'logs':str(self.logs),'foreground_job':self.jobs.active()}

    def ensure_motion_ready(self):
        if not self.owner_status()['ready']:
            raise ValueError('距離監視の準備、または有効なUWB距離を確認できません。移動は許可しません。GUIとowner.logを確認してください。')

    def watch(self):
        previous=None
        while not self.stopped.wait(.2):
            status=self.owner_status()
            self.event('service',name='owner',label=status['label'],
                       detail=f'{self.far_m:g}m以上を{self.hold_s:g}秒で「ここだよ」。{self.near_m:g}m以内で再通知可能。')
            if status['state']!=previous:
                self.event('event',message='ここだよ監視：'+status['label']);previous=status['state']
            if self.motion_job:
                with self.jobs.lock:
                    entry=self.jobs.entries.get(self.motion_job)
                    if entry is None or entry['process'].poll() is not None:
                        self.motion_job=None
            if self.motion_job and not status['ready']:
                self.jobs.stop(self.motion_job,'owner_monitor_unavailable')
                self.event('event',message='距離監視の更新停止により、動作の中断を要求しました。')
                self.motion_job=None

    def close(self):
        self.stopped.set()
        if self.watcher is not None:
            self.watcher.join(timeout=2)
        end_process(self.owner)
        end_process(self.gui,4)
        self.temporary.cleanup()
