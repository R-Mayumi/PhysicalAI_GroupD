"""実機なしで、引数・子プロセス・実際のMCP stdio通信を検証。"""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from jobs import Jobs
from routes import Routes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        navigation = self.root/'make_code/navigation'
        navigation.mkdir(parents=True)
        (navigation/'map.json').write_text(json.dumps({'desk':{'x':1,'y':2,'yaw':0}}))
        perception = self.root/'make_code/perception'
        perception.mkdir(parents=True)
        (perception/'mode3.py').write_text('raise RuntimeError("mockで認識を起動した")')
        self.routes = Routes(self.root)
        self.jobs = Jobs(self.routes, sys.executable, 5)
        self.addCleanup(self.jobs.close)

    def script(self, relative, body='print("fixture called")'):
        p = self.root/relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
        return p

    def finished(self, job):
        end = time.monotonic()+5
        while time.monotonic()<end:
            state = self.jobs.status(job['job_id'])
            if state['status']=='exited':
                return state
            time.sleep(.02)
        self.fail('子プロセスが終了しない')

    def test_feedback_from_child_is_returned_in_job_status(self):
        self.script('go2_voice_Yoshida.py', 'print("[Go2] すでに立っています。立ち上がり動作を省略します。", flush=True)')
        result = self.finished(self.jobs.start(self.routes.action('stand', {})))
        self.assertEqual(result['feedback'], ['すでに立っています。立ち上がり動作を省略します。'])

    def test_state_configuration_reaches_action_child(self):
        self.routes.state_policy = self.root/'policy.json'
        self.routes.log_dir = self.root/'records'
        script, args, _ = self.routes.action('stand', {})
        self.assertEqual(script.name, 'go2_voice_Yoshida.py')
        self.assertEqual(args[args.index('--state-policy')+1], str(self.routes.state_policy.resolve()))
        self.assertEqual(args[args.index('--log-dir')+1], str(self.routes.log_dir.resolve()))
        # 他担当の経路へYoshida用の設定を混入させない。
        self.script('make_code/navigation/goto.py')
        self.assertNotIn('--state-policy', self.routes.goto_location('desk')[1])

    def test_named_and_coordinate_navigation_routes(self):
        self.script('make_code/navigation/goto.py')
        self.assertEqual(self.routes.goto_location('desk')[0].name, 'navigation_session.py')
        script,args,_ = self.routes.goto_pose(-1,2,.3)
        self.assertEqual(script.name, 'go2_goto.py')
        self.assertEqual(args, ['--','-1','2','0.3'])
        for values in [(True,0,0),(float('nan'),0,0),(0,float('inf'),0)]:
            with self.assertRaises(ValueError):
                self.routes.goto_pose(*values)

    def test_named_navigation_ignores_legacy_perception_settings_and_missing_mode3(self):
        self.script('make_code/navigation/goto.py')
        (self.root/'make_code/perception/mode3.py').unlink()
        self.routes.perception_python='/missing/perception/bin/python'
        self.routes.mode3_config=self.root/'missing.yaml'
        script,args,_=self.routes.goto_location('desk')
        self.assertEqual(script.name,'navigation_session.py')
        self.assertNotIn('--perception-python',args)
        self.assertNotIn('--mode3-config',args)

    def test_reject_arbitrary_paths_options_and_unknown_actions(self):
        for name,params in [('unknown',{}),('shake_hand',{'duration_s':1}),('forward',{'speed_mps':True})]:
            with self.assertRaises(ValueError):
                self.routes.action(name,params)
        with self.assertRaises(ValueError):
            self.routes.goto_location('--map=/tmp/other')
        with self.assertRaises(ValueError):
            self.routes.feature('../../anything.py')
        with self.assertRaises(ValueError):
            self.jobs.start(self.routes.goto_location('desk'))

    def test_mock_navigation_does_not_execute_original_file(self):
        self.script('make_code/navigation/goto.py', 'raise RuntimeError("実機用を起動した")')
        result = self.finished(self.jobs.start(self.routes.goto_location('desk')))
        self.assertEqual(result['exit_code'],0)
        response = json.loads(result['output_tail'])
        self.assertTrue(response['simulated'])
        self.assertFalse(response['hardware_executed'])
        self.assertIn('goto.py',response['target_script'])
        self.assertEqual([Path(command[1]).name for command in response['commands']],['goto.py'])
        self.assertFalse(response['perception_started'])

    def test_real_route_executes_registered_python_with_literal_arguments(self):
        self.routes.mode = 'real'
        self.script('make_code/navigation/go2_goto.py','import sys,json; print(json.dumps(sys.argv[1:]))')
        result = self.finished(self.jobs.start(self.routes.goto_pose(-1,2,.3)))
        self.assertEqual(json.loads(result['output_tail']),['--','-1','2','0.3'])

    def test_action_payload_preserves_unspecified_values(self):
        self.script('go2_voice_Yoshida.py', 'import sys,json; from pathlib import Path; print(Path(sys.argv[-1]).read_text())')
        result = self.finished(self.jobs.start(self.routes.action('forward',{'distance_m':.1})))
        payload=json.loads(result['output_tail'])
        self.assertEqual(payload['actions'][0]['params'],{'distance_m':.1,'speed_mps':None,'duration_s':None})

    def test_only_one_running_job_and_interrupt(self):
        self.routes.mode='real'
        self.script('make_code/navigation/go2_goto.py', 'import time; time.sleep(30)')
        job=self.jobs.start(self.routes.goto_pose(1,2,0))
        with self.assertRaises(ValueError):
            self.jobs.start(self.routes.goto_pose(1,2,0))
        self.jobs.stop(job['job_id'])
        result=self.finished(job)
        self.assertEqual(result['stop_requested'],'user')
        self.assertFalse(result['physical_stop_verified'])

    def test_deadline_requests_interrupt_without_status_polling(self):
        self.routes.mode='real'
        self.script('make_code/navigation/go2_goto.py','import time; time.sleep(30)')
        self.jobs.timeout=.1
        result=self.finished(self.jobs.start(self.routes.goto_pose(1,2,0)))
        self.assertEqual(result['stop_requested'],'timeout')


class StdioTests(unittest.IsolatedAsyncioTestCase):
    def connect(self):
        params=StdioServerParameters(command=sys.executable,args=[str(HERE/'server.py'),'--project-root',str(ROOT)])
        return Client(params)

    async def wait_job(self,client,job):
        for _ in range(100):
            response=await client.call_tool('job_status',{'job_id':job['job_id']})
            self.assertFalse(response.is_error)
            data=response.structured_content
            if data['status']=='exited':
                return data
            await asyncio.sleep(.03)
        self.fail('MCPジョブの終了待ちタイムアウト')

    async def test_stdio_tool_discovery_and_real_mock_action_process(self):
        async with self.connect() as client:
            tools=(await client.list_tools()).tools
            self.assertEqual({t.name for t in tools},{'action','goto_location','goto_pose','start_feature','job_status','stop','runtime_status'})
            for name in ('shake_hand','sit_down','inspect_surroundings'):
                reply=await client.call_tool('action',{'name':name})
                self.assertFalse(reply.is_error)
                job=await self.wait_job(client,reply.structured_content)
                self.assertEqual(job['exit_code'],0,job['output_tail'])
                result=json.loads(job['output_tail'])
                self.assertEqual(result['actions'][0]['action'],name)
                self.assertFalse(result['real_robot_enabled'])

    async def test_stdio_navigation_uses_both_original_entry_points(self):
        async with self.connect() as client:
            for tool,args,file in [('goto_location',{'location':'位置A'},'goto.py'),
                                   ('goto_pose',{'x':-1.0,'y':2.0},'go2_goto.py')]:
                reply=await client.call_tool(tool,args)
                self.assertFalse(reply.is_error)
                job=await self.wait_job(client,reply.structured_content)
                self.assertEqual(job['exit_code'],0,job['output_tail'])
                result=json.loads(job['output_tail'])
                self.assertEqual(Path(result['target_script']).name,file)
                self.assertFalse(result['hardware_executed'])

    async def test_stdio_invalid_tool_arguments_do_not_start_job(self):
        async with self.connect() as client:
            for tool,args in [('action',{'name':'../../arbitrary.py'}),
                              ('action',{'name':'sit_down','params':{'duration_s':1.0}}),
                              ('goto_pose',{'x':True,'y':0.0}),
                              ('job_status',{'job_id':'unknown'})]:
                reply=await client.call_tool(tool,args)
                self.assertTrue(reply.is_error,(tool,args))


if __name__=='__main__':
    unittest.main()
