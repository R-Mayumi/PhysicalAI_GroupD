"""実際の子プロセスとMCPを使うが、カメラ・API・ROS・実機は起動しない。"""
import asyncio
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jobs import Jobs
from navigation_targets import destinations, validate_destination
import navigation_session as session
from routes import Routes
import voice_client

ROOT = Path(__file__).resolve().parents[1]


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('navigation','perception'):
            (self.root/'make_code'/name).mkdir(parents=True)
        self.map = self.root/'make_code/navigation/map.json'
        self.map.write_text(json.dumps({'region':{'位置A':{'x':1,'y':2,'yaw':0}}, 'object':['椅子']}))
        self.args = SimpleNamespace(project_root=self.root,location='位置A',mode='real',net_if='test-nic',
                                    perception_python=sys.executable,mode3_config=None,log_dir=None,
                                    startup_timeout=1,stop_grace=.3,perception_stop_grace=.3)
        self.fake_scripts()

    def fake_scripts(self, *, ready=True, fail=False, stale=False, wrong_pid=False, nav_seconds=.12, nav_code=0, delay=0):
        nav = '''import json,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[2]
def event(name):
 with (root/'events').open('a') as f: f.write(name+'\\n')
event('goto_start')
(root/'arguments.json').write_text(json.dumps(sys.argv[1:]))
try:
 time.sleep(NAV_SECONDS)
finally:
 event('goto_end')
raise SystemExit(NAV_CODE)
'''.replace('NAV_SECONDS',str(nav_seconds)).replace('NAV_CODE',str(nav_code))
        mode = '''import argparse,json,os,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--status-file',type=Path);args,_=p.parse_known_args()
root=Path(__file__).resolve().parents[2]
def event(name):
 with (root/'events').open('a') as f: f.write(name+'\\n')
event('mode3_start')
started=time.monotonic()
try:
 while True:
  now=time.monotonic()
  if FAIL and now-started>.18: raise SystemExit(3)
  if READY and now-started>=DELAY and (not STALE or not args.status_file.exists()):
   tmp=args.status_file.with_suffix('.tmp')
   tmp.write_text(json.dumps({'pid':1 if WRONG_PID else os.getpid(),'ready_at':now,'expires_at':now+.22}))
   os.replace(tmp,args.status_file)
  time.sleep(.02)
finally:
 event('mode3_end')
'''
        for key,value in [('READY',ready),('FAIL',fail),('STALE',stale),('WRONG_PID',wrong_pid),('DELAY',delay)]:
            mode = mode.replace(key,repr(value))
        (self.root/'make_code/navigation/goto.py').write_text(nav)
        (self.root/'make_code/perception/mode3.py').write_text(mode)

    def events(self):
        path = self.root/'events'
        return path.read_text().splitlines() if path.exists() else []

    def test_ready_before_navigation_and_both_finish_after_success(self):
        result,code = session.run(self.args)
        self.assertEqual(code,0,result)
        self.assertEqual(self.events(),['mode3_start','goto_start','goto_end','mode3_end'])
        self.assertTrue(result['children_exited'])
        self.assertFalse(result['physical_stop_verified'])
        self.assertEqual(json.loads((self.root/'arguments.json').read_text()),['--net-if','test-nic','位置A'])

    def test_mode3_startup_failure_prevents_navigation(self):
        self.fake_scripts(ready=False,fail=True)
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertFalse(result['goto_started'])
        self.assertNotIn('goto_start',self.events())
        self.assertTrue(result['children_exited'])

    def test_mode3_no_first_result_times_out_without_navigation(self):
        self.fake_scripts(ready=False)
        self.args.startup_timeout=.18
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertFalse(result['goto_started'])
        self.assertTrue(result['children_exited'])

    def test_mode3_crash_interrupts_running_navigation(self):
        self.fake_scripts(fail=True,nav_seconds=3)
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertTrue(result['goto_started'])
        self.assertIn('goto_end',self.events())
        self.assertTrue(result['children_exited'])

    def test_stale_recognition_interrupts_navigation_even_if_mode3_alive(self):
        self.fake_scripts(stale=True,nav_seconds=3)
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertIn('認識更新',result['error'])
        self.assertTrue(result['children_exited'])

    def test_wrong_process_marker_never_allows_navigation(self):
        self.fake_scripts(wrong_pid=True)
        self.args.startup_timeout=.2
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertFalse(result['goto_started'])

    def test_navigation_failure_stops_mode3(self):
        self.fake_scripts(nav_code=4)
        result,code = session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertEqual(result['goto_exit_code'],4)
        self.assertEqual(self.events()[-1],'mode3_end')

    def test_stop_during_startup_does_not_launch_navigation(self):
        self.fake_scripts(ready=False)
        stop = threading.Event()
        timer = threading.Timer(.12,stop.set);timer.start();self.addCleanup(timer.cancel)
        result,code = session.run(self.args,stop)
        self.assertEqual(code,130)
        self.assertFalse(result['goto_started'])
        self.assertTrue(result['children_exited'])

    def test_stop_during_navigation_ends_both_children(self):
        self.fake_scripts(nav_seconds=3)
        stop = threading.Event()
        timer=threading.Timer(.25,stop.set);timer.start();self.addCleanup(timer.cancel)
        result,code=session.run(self.args,stop)
        self.assertEqual(code,130)
        self.assertTrue(result['goto_started'])
        self.assertTrue(result['children_exited'])

    def test_second_child_launch_error_cleans_up_first_child(self):
        original = session.subprocess.Popen
        def launch(command, **kwargs):
            if Path(command[1]).name=='goto.py': raise OSError('cannot start navigation')
            return original(command, **kwargs)
        with patch.object(session.subprocess,'Popen',side_effect=launch):
            result,code=session.run(self.args)
        self.assertNotEqual(code,0)
        self.assertTrue(result['children_exited'])
        self.assertIn('mode3_end',self.events())

    def test_unregistered_goal_rejected_before_either_process(self):
        self.args.location='unknown'
        with patch.object(session.subprocess,'Popen') as launch:
            with self.assertRaises(ValueError): session.run(self.args)
        launch.assert_not_called()

    def test_mock_plans_both_original_scripts_without_executing_either(self):
        self.args.mode='mock'
        result,code=session.run(self.args)
        self.assertEqual(code,0)
        self.assertFalse(result['hardware_executed'])
        self.assertEqual([Path(c[1]).name for c in result['commands']],['mode3.py','goto.py'])
        self.assertEqual(self.events(),[])

    def test_mcp_job_deadline_interrupts_both_processes(self):
        self.fake_scripts(nav_seconds=5)
        routes=Routes(self.root,mode='real')
        jobs=Jobs(routes,sys.executable,timeout=.4);self.addCleanup(jobs.close)
        job=jobs.start(routes.goto_location('位置A'))
        deadline=time.monotonic()+4
        while time.monotonic()<deadline:
            state=jobs.status(job['job_id'])
            if state['status']=='exited': break
            time.sleep(.03)
        self.assertEqual(state['status'],'exited',state)
        result=json.loads(state['output_tail'].splitlines()[-1])
        self.assertTrue(result['children_exited'])
        self.assertEqual(state['stop_requested'],'timeout')
        self.assertNotEqual(state['exit_code'],0)

    def test_map_supports_flat_and_region_formats(self):
        self.assertEqual(set(destinations(self.root)),{'位置A'})
        self.map.write_text(json.dumps({'desk':{'x':1,'y':2,'yaw':0}}))
        self.assertEqual(validate_destination(self.root,'desk')['x'],1)
        self.map.write_text(json.dumps({'region':{'x':1,'y':2,'yaw':0}}))
        self.assertEqual(set(destinations(self.root)),{'region'})

    def test_map_invalid_numbers_and_duplicate_keys_rejected(self):
        for text in ['{"A":{"x":NaN,"y":0,"yaw":0}}','{"A":{},"A":{}}','{"A":{"x":1e999,"y":0,"yaw":0}}']:
            self.map.write_text(text)
            with self.assertRaises(ValueError): destinations(self.root)


class NaturalLanguageTests(unittest.IsolatedAsyncioTestCase):
    async def test_named_goal_reaches_composite_via_actual_mcp(self):
        remote = hasattr(voice_client, 'choose_remote')
        options = ['--interpreter','openrouter'] if remote else []
        args=voice_client.parser().parse_args(['--text','位置Aに行ってください','--mode','mock',*options])
        answer={'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':[{
            'type':'function','function':{'name':'goto_location','arguments':'{"location":"位置A"}'}}]}}]}
        if remote:
            import openrouter_api
            chooser = patch.object(openrouter_api,'post',return_value=answer)
        else:
            chooser = patch.object(voice_client,'choose_tool',return_value=('goto_location',{'location':'位置A'}))
        with chooser as post, redirect_stderr(io.StringIO()):
            result=await voice_client.run(args)
        self.assertEqual(result['tool'],'goto_location')
        self.assertEqual(result['job']['exit_code'],0,result['job']['output_tail'])
        planned=json.loads(result['job']['output_tail'])
        self.assertEqual([Path(c[1]).name for c in planned['commands']],['mode3.py','goto.py'])
        self.assertFalse(planned['hardware_executed'])
        if remote:
            tools=post.call_args.args[1]['tools']
            self.assertNotIn('mode3',[tool['function']['name'] for tool in tools])
            self.assertIn('位置A',post.call_args.args[1]['messages'][0]['content'])
