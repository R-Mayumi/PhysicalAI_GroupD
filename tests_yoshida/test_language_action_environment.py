"""周囲確認の命令・点群・読み取り専用接続を検査。実機は使用しない。"""
import io
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

import go2_voice_Yoshida as app
import go2_environment_Yoshida as env


class EnvironmentTests(unittest.TestCase):
    def plan(self):
        return app.validate_plan(app.envelope([app.raw_action('inspect_surroundings')]))

    def test_aliases_and_empty_params(self):
        for phrase in ('周り見て', '周りを見て', '周囲環境', '周囲環境を確認して'):
            plan = app.validate_plan(app.parse_rule(phrase))
            self.assertEqual(plan['actions'][0]['action'], 'inspect_surroundings')
            self.assertEqual(plan['actions'][0]['params'], {})
        variants = app.command_schema()['properties']['actions']['items']['oneOf']
        self.assertIn('inspect_surroundings', [v['properties']['action']['const'] for v in variants])
        self.assertIn('inspect_surroundings', app.CLASSIFY_PROMPT)

    def test_mixed_plans_and_motion_parameters_rejected(self):
        for document in (
            app.envelope([app.raw_action('forward'), app.raw_action('inspect_surroundings')]),
            app.envelope([app.raw_action('inspect_surroundings'), app.raw_action('inspect_surroundings')]),
            app.envelope([{'action': 'inspect_surroundings', 'params': {'duration_s': 1}}]),
        ):
            with self.assertRaises(app.CommandError):
                app.validate_plan(document)
        with self.assertRaises(app.CommandError):
            app.parse_rule('周りを見ないで')
        self.assertEqual(app.parse_rule('周り見て、止まって')['actions'][0]['action'], 'stop')

    def test_mock_does_not_invent_clearance_or_connect(self):
        with patch.object(env, 'run_check', side_effect=AssertionError('実機接続')), \
             patch.object(app, 'Robot', side_effect=AssertionError('動作初期化')):
            result = app.simulate(self.plan())
        self.assertEqual(result['environment']['geometry_status'], 'not_observed')
        self.assertEqual(result['environment']['directions'], {})
        self.assertFalse(result['motion_commands_sent'])

    def args(self, calibration):
        return NS(lidar_calibration=calibration, lidar_seconds=3.0, sdk_path=None, net_if='eth0')

    def test_real_diagnostic_uses_read_only_backend_without_robot(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'calibration.json'
            path.write_text(json.dumps({'lidar_xyz_m': [0,0,0], 'lidar_rpy_rad':[0,0,0], 'ground_z_m':-.32}))
            report = {'geometry_status': 'computed', 'directions': {'前進': {'geometry_clear': False, 'reason': '障害物あり'}},
                      'motion_authorized': False, 'calibration_independently_verified': False}
            with patch.object(app, 'Robot', side_effect=AssertionError('動作初期化')), \
                 patch.object(app, 'prepare_sdk'), patch.object(app, 'network_interface', return_value='eth0'), \
                 patch.object(env, 'run_check', return_value=report) as check:
                result = app.execute_real(self.plan(), self.args(path))
            check.assert_called_once()
            self.assertEqual(result['status'], 'environment_observed')
            self.assertFalse(result['motion_commands_sent'])
            self.assertIn('移動許可ではありません', result['summary'])

    def test_missing_calibration_or_bad_observation_duration_fails_before_sdk(self):
        with patch.object(app, 'prepare_sdk', side_effect=AssertionError('SDK初期化')):
            with self.assertRaises(app.CommandError):
                app.execute_real(self.plan(), self.args(None))
            for seconds in (0, 11, math.nan):
                args = self.args(Path('unused'))
                args.lidar_seconds = seconds
                with self.assertRaises(app.CommandError):
                    app.execute_real(self.plan(), args)

    def cloud(self, obstacle=False):
        points = [((i+.5)*.05, (j+.5)*.05, -.32) for i in range(-30,30) for j in range(-30,30)]
        if obstacle:
            points.append((.60, .025, -.1))
        return NS(header=NS(frame_id='utlidar_lidar', stamp=NS(sec=10, nanosec=0)),
                  width=len(points), height=1, point_step=12, row_step=12*len(points),
                  fields=[NS(name=n, offset=i*4, datatype=7, count=1) for i,n in enumerate('xyz')],
                  is_bigendian=False, data=b''.join(struct.pack('<fff', *p) for p in points))

    def test_synthetic_floor_and_obstacle_block_forward(self):
        calibration = env.Calibration((0,0,0), env.rotation((0,0,0)), -.32)
        pose = env.Pose(10, (0,0), (0,0,0), 0, 0)
        for obstacle in (False, True):
            local = env.LocalMap()
            local.update(self.cloud(obstacle), 10, pose, calibration)
            model = local.snapshot(pose, 10.01)
            reason = env.safety_monitor(model, (.08,0,0), (0,0), 10.01)
            if obstacle:
                self.assertIn('障害物', reason)
            else:
                self.assertIsNone(reason)
            with self.assertRaises(env.SafetyError):
                local.snapshot(pose, 10.5)

    def test_invalid_coordinates_and_moving_robot_are_not_a_clear_result(self):
        cloud = self.cloud()
        cloud.header.frame_id = 'unknown'
        with self.assertRaises(ValueError):
            list(env.cloud_xyz(cloud))
        state = {'position':(0,0,0), 'velocity':(.1,0,0), 'rpy':(0,0,0), 'yaw_speed':0, 'received':10}
        with self.assertRaises(env.SafetyError):
            env.diagnostic_pose(state,10)
        self.assertIn('確認できません', env.summarize({'geometry_status':'not_computed', 'error':'受信断'}))

    def test_read_only_dds_acquisition_runs_geometry_end_to_end(self):
        cloud = self.cloud()
        subscriptions, closed, initializations = [], [], []
        class Subscriber:
            def __init__(self, topic, cls):
                self.topic = topic
                subscriptions.append(topic)
            def Init(self, callback, depth=None):
                if self.topic == 'rt/utlidar/cloud':
                    callback(cloud)
                else:
                    callback(NS(position=(0,0,0), velocity=(0,0,0),
                                imu_state=NS(rpy=(0,0,0)), yaw_speed=0,
                                error_code=100, body_height=.32, mode=0))
            def Close(self):
                closed.append(self.topic)
        modules = {}
        for name in ('unitree_sdk2py.core.channel', 'unitree_sdk2py.idl.sensor_msgs.msg.dds_',
                     'unitree_sdk2py.idl.unitree_go.msg.dds_'):
            modules[name] = ModuleType(name)
        modules['unitree_sdk2py.core.channel'].ChannelFactoryInitialize = lambda *args: initializations.append(args)
        modules['unitree_sdk2py.core.channel'].ChannelSubscriber = Subscriber
        modules['unitree_sdk2py.idl.sensor_msgs.msg.dds_'].PointCloud2_ = object
        modules['unitree_sdk2py.idl.unitree_go.msg.dds_'].SportModeState_ = object
        with patch.dict(sys.modules, modules):
            report = env.run_check('test-interface', .03,
                                   env.Calibration((0,0,0),env.rotation((0,0,0)),-.32))
        self.assertEqual(report['geometry_status'], 'computed')
        self.assertFalse(report['motion_authorized'])
        self.assertEqual(report['clouds_received'], 1)
        self.assertEqual(len(report['directions']), 6)
        self.assertCountEqual(closed, subscriptions)
        self.assertEqual(initializations, [(0,'test-interface')])

    def test_cli_failure_does_not_claim_motion_was_sent(self):
        with patch.object(sys, 'stdout', new_callable=io.StringIO), \
             patch.object(sys, 'stderr', new_callable=io.StringIO) as err:
            status = app.main(['--text','周り見て','--engine','rule','--mode','real'])
        self.assertEqual(status,2)
        failure = json.loads(err.getvalue().splitlines()[-1])
        self.assertFalse(failure['motion_may_have_occurred'])


if __name__ == '__main__':
    unittest.main()
