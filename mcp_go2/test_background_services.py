"""常駐監視・GUI・MCPの寿命を、実機と外部APIを使わず検証する。"""
import asyncio
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
import urllib.request

from background_services import BackgroundServices
from jobs import Jobs
from routes import Routes
import robot_app
import voice_client
import go2_presentation as gui
import go2_owner_call as owner
from make_code.camera.go2_camera import Frames
from make_code.presentation_events import publish
from make_code.perception.src.audio_guard import audio_slot

ROOT=Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as channel:
        channel.bind(('127.0.0.1',0))
        return channel.getsockname()[1]


class DashboardTests(unittest.TestCase):
    def test_motion_is_measured_and_stale_data_is_not_shown_as_current(self):
        dashboard=gui.Dashboard()
        sample=SimpleNamespace(velocity=[.1,0,0],yaw_speed=0,error_code=100)
        with patch.object(gui.time,'monotonic',return_value=1):
            dashboard.receive_motion(gui.MOTION_TOPICS[0],sample)
            dashboard.refresh_motion()
            self.assertEqual(dashboard.motion,{'label':'移動中','code':100})
        with patch.object(gui.time,'monotonic',return_value=2):
            dashboard.refresh_motion()
            self.assertEqual(dashboard.motion['label'],'運動状態の更新停止')
            self.assertFalse(dashboard.snapshot(Frames())['robot_connected'])

    def test_transcript_intent_and_actual_python_or_ros_calls_share_state(self):
        dashboard=gui.Dashboard()
        dashboard.receive_event({'kind':'transcript','text':'位置Aに行って','source':'文字入力'})
        dashboard.receive_event({'kind':'intent','label':'goto_location(位置A)','dry_run':False})
        dashboard.receive_event({'kind':'function','function':'goto.py'})
        dashboard.receive_event({'kind':'function','function':'mode3.py'})
        dashboard.receive_event({'kind':'command','command':'navigation/start'})
        state=dashboard.snapshot(Frames())
        self.assertEqual(state['voice']['text'],'位置Aに行って')
        self.assertEqual(state['voice']['functions'],['goto.py','mode3.py','navigation/start'])

    def test_invalid_uwb_value_cannot_break_json_state(self):
        dashboard=gui.Dashboard()
        dashboard.receive_event({'kind':'uwb','distance':float('nan'),'separation':'far'})
        state=dashboard.snapshot(Frames())
        self.assertIsNone(state['uwb']['distance'])
        self.assertEqual(state['uwb']['label'],'測定値が無効')
        json.dumps(state,allow_nan=False)

    def test_stale_distance_and_service_heartbeat_are_visible(self):
        dashboard=gui.Dashboard()
        with patch.object(gui.time,'monotonic',return_value=1):
            dashboard.receive_event({'kind':'uwb','distance':3.5,'separation':'far'})
            dashboard.receive_event({'kind':'service','name':'owner','label':'距離を監視中'})
        with patch.object(gui.time,'monotonic',return_value=4):
            dashboard.refresh_uwb()
            state=dashboard.snapshot(Frames())
        self.assertIsNone(state['uwb']['distance'])
        self.assertEqual(state['services']['owner']['label'],'更新停止')


class SeparationTests(unittest.TestCase):
    def test_three_meter_five_second_rule_and_near_rearm(self):
        monitor=owner.Separation(3,2,5)
        for index in range(26):
            monitor.observe(index*.2,3.1,0)
        self.assertTrue(monitor.take_alert(5))
        self.assertFalse(monitor.take_alert(5.1))
        monitor.observe(5.2,1.9,0)
        for index in range(26): monitor.observe(6+index*.2,3.1,0)
        self.assertTrue(monitor.take_alert(11))

    def test_missing_invalid_or_near_data_never_triggers_alert(self):
        for distance,error in [(3.5,1),(float('nan'),0),(0,0),(2.9,0)]:
            monitor=owner.Separation(3,2,5)
            for index in range(30): monitor.observe(index*.2,distance,error)
            self.assertFalse(monitor.take_alert(5.8))
        monitor=owner.Separation(3,2,5)
        monitor.observe(0,4,0);monitor.observe(5,4,0)
        self.assertFalse(monitor.take_alert(5))


class ServicesTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for relative in ['go2_presentation.py','make_code/presentation.html','make_code/camera/go2_camera.py']:
            target=self.root/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
        self.routes=Routes(self.root,mode='mock')
        self.jobs=Jobs(self.routes,sys.executable);self.addCleanup(self.jobs.close)
        self.service=BackgroundServices(self.routes,sys.executable,self.jobs,port=free_port())
        self.addCleanup(self.service.close)

    def fetch(self):
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(self.service.status()['url']+'state',timeout=2) as response:
            return json.load(response)

    def test_gui_and_event_bridge_run_without_consuming_motion_job(self):
        self.service.start()
        self.assertIsNone(self.jobs.active())
        self.assertIsNone(self.service.owner)
        publish('transcript',socket_path=str(self.service.socket_path),text='こんにちは',source='テスト')
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            state=self.fetch()
            if state['voice'].get('text')=='こんにちは':break
            time.sleep(.05)
        self.assertTrue(state['demo'])
        self.assertEqual(state['voice']['text'],'こんにちは')
        self.assertEqual(state['session_id'],str(self.service.socket_path))
        self.service.close()
        self.assertIsNotNone(self.service.gui.poll())

    def test_real_monitor_stale_or_missing_blocks_motion(self):
        self.routes.mode='real'
        self.service.owner=Mock(pid=123);self.service.owner.poll.return_value=None
        with self.assertRaisesRegex(ValueError,'移動は許可しません'):
            self.service.ensure_motion_ready()
        self.service.owner_health.write_text(json.dumps({'pid':123,'updated_at':time.monotonic(),'uwb_fresh':True}))
        self.service.ensure_motion_ready()
        self.service.owner_health.write_text(json.dumps({'pid':123,'updated_at':time.monotonic()-3,'uwb_fresh':True}))
        with self.assertRaises(ValueError):self.service.ensure_motion_ready()
        self.service.owner=None

    def test_dead_monitor_requests_active_motion_to_stop(self):
        self.routes.mode='real'
        self.jobs.entries['move']={'process':Mock()};self.jobs.entries['move']['process'].poll.return_value=None
        self.jobs.stop=Mock();self.service.motion_job='move'
        worker=threading.Thread(target=self.service.watch);worker.start()
        time.sleep(.25);self.service.stopped.set();worker.join()
        self.jobs.stop.assert_called_once_with('move','owner_monitor_unavailable')
        self.jobs.entries.clear()

    def test_completed_motion_is_not_reported_as_interrupted(self):
        self.routes.mode='real'
        self.jobs.entries['done']={'process':Mock()};self.jobs.entries['done']['process'].poll.return_value=0
        self.jobs.stop=Mock();self.service.motion_job='done'
        worker=threading.Thread(target=self.service.watch);worker.start()
        time.sleep(.25);self.service.stopped.set();worker.join()
        self.jobs.stop.assert_not_called()
        self.jobs.entries.clear()

    def test_live_owner_command_never_sends_competing_motion_stop(self):
        self.routes.mode='real'
        def launch(command,name):
            if name=='gui':return Mock(poll=Mock(return_value=None))
            self.assertNotIn('--stop-after-audio',command)
            self.assertIn('--status-file',command)
            return Mock(poll=Mock(return_value=1))
        response=Mock();response.__enter__=Mock(return_value=Mock(read=Mock(return_value=json.dumps({'session_id':str(self.service.socket_path)}).encode())));response.__exit__=Mock(return_value=False)
        with patch.object(self.service,'launch',side_effect=launch),patch('background_services.urllib.request.build_opener',return_value=Mock(open=Mock(return_value=response))):
            self.service.start()
        self.service.stopped.set();self.service.watcher.join()
        self.service.gui=self.service.owner=None


class AudioTests(unittest.IsolatedAsyncioTestCase):
    async def test_speech_lock_serializes_and_releases_after_exception(self):
        import os
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'GO2_AUDIO_LOCK':str(Path(directory)/'audio.lock')}):
            order=[]
            async def first():
                async with audio_slot():
                    order.append('first');await asyncio.sleep(.08);order.append('first_end')
            async def second():
                await asyncio.sleep(.01)
                async with audio_slot():order.append('second')
            await asyncio.gather(first(),second())
            self.assertEqual(order,['first','first_end','second'])
            with self.assertRaises(RuntimeError):
                async with audio_slot():raise RuntimeError('test')
            async with audio_slot() as acquired:self.assertTrue(acquired)

    async def test_expired_or_no_longer_far_speech_is_discarded(self):
        import os
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'GO2_AUDIO_LOCK':str(Path(directory)/'audio.lock')}):
            async with audio_slot(time.monotonic()-1) as acquired:self.assertFalse(acquired)
            async with audio_slot(keep_waiting=lambda:False) as acquired:self.assertFalse(acquired)


class InputTests(unittest.IsolatedAsyncioTestCase):
    async def test_idle_input_can_be_cancelled_without_a_blocked_thread(self):
        import os
        read_fd,write_fd=os.pipe()
        try:
            with os.fdopen(read_fd,'r') as incoming,patch.object(sys,'stdin',incoming),redirect_stderr(io.StringIO()):
                task=asyncio.create_task(robot_app.read_command('test> '))
                await asyncio.sleep(.01)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):await task
        finally:
            os.close(write_fd)


class PersistentAppTests(unittest.IsolatedAsyncioTestCase):
    async def test_multiple_commands_reuse_mcp_and_keep_gui(self):
        args=robot_app.parser().parse_args(['--keyboard','--mode','mock','--dashboard-port',str(free_port())])
        original=robot_app.connection
        with patch.object(robot_app,'connection',wraps=original) as connected,patch.object(robot_app,'read_command',AsyncMock(side_effect=['止まって','止まって','q'])),redirect_stdout(io.StringIO()) as output,redirect_stderr(io.StringIO()):
            await robot_app.run_app(args)
        self.assertEqual(connected.call_count,1)
        results=[json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(results),2)
        self.assertTrue(all(result['tool']=='stop' and result['job']['exit_code']==0 for result in results))

    async def test_gui_receives_transcript_and_intent_from_persistent_client(self):
        args=robot_app.parser().parse_args(['--keyboard','--mode','mock','--dashboard-port',str(free_port())])
        args.with_services=True
        async with robot_app.connection(args) as client:
            state=robot_app.data(await client.call_tool('runtime_status',{}));args.presentation_socket=state['events_socket']
            current=voice_client.parser().parse_args(['--text','止まって']);current.presentation_socket=args.presentation_socket
            with redirect_stderr(io.StringIO()):await voice_client.run(current,client)
            def fetch():
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open(state['url']+'state',timeout=2) as response:return json.load(response)
            result=await asyncio.to_thread(fetch)
            self.assertEqual(result['voice']['text'],'止まって')
            self.assertEqual(result['voice']['intent'],'停止')
            self.assertTrue(robot_app.data(await client.call_tool('runtime_status',{}))['gui_running'])


class PythonEnvironmentTests(unittest.TestCase):
    def test_normalized_python_keeps_the_virtual_environment_prefix(self):
        from python_runtime import executable_path
        executable=executable_path(sys.executable)
        child=subprocess.check_output([executable,'-c','import sys;print(sys.prefix)'],text=True).strip()
        self.assertEqual(Path(child),Path(sys.prefix))
        self.assertEqual(executable,str(Path(sys.executable).absolute()))
