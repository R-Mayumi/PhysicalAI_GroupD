from ops import ROOT, UNDERLAY, run, status
from control_env import build_env, cmake_args
env=build_env();source=ROOT/'dependency_sources'
run('l07_controls_retry01',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/controls_retry01','build',
    '--base-paths',*[source/n for n in ['ros2_control','ros2_controllers','control_msgs','realtime_tools','xacro']],
    '--packages-up-to','ros2_control','joint_state_broadcaster','imu_sensor_broadcaster','xacro',
    '--build-base',ROOT/'build/controls','--install-base',ROOT/'prefix/controls','--merge-install',
    '--executor','sequential','--event-handlers','console_cohesion+','--cmake-args',*cmake_args(),
    '-Dament_cmake_gen_version_h_DIR='+str(ROOT/'prefix/control_deps/share/ament_cmake_gen_version_h/cmake')],env=env,timeout=1500)
status('L07','進行中','独立ros2_control2.54.4/Broadcaster等のビルド成功。固定Guide構築・active化へ進む。')
