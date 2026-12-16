"""Extend the local libcap link path to executable targets as well as shared libs."""
from ops import ROOT, UNDERLAY, run, status
from control_env import build_env, cmake_args
env=build_env();source=ROOT/'dependency_sources'
args=[x for x in cmake_args() if not x.startswith('-DCMAKE_CXX_FLAGS=')]
args+=['-DCMAKE_CXX_FLAGS=-I'+str(ROOT/'prefix/native_dev/usr/include')+' -include stdexcept',
       '-DCMAKE_EXE_LINKER_FLAGS=-L'+str(ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu'),
       '-Dament_cmake_gen_version_h_DIR='+str(ROOT/'prefix/control_deps/share/ament_cmake_gen_version_h/cmake')]
run('l07_controls_retry03',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/controls_retry03','build',
    '--base-paths',*[source/n for n in ['ros2_control','ros2_controllers','control_msgs','realtime_tools','xacro']],
    '--packages-up-to','ros2_control','joint_state_broadcaster','imu_sensor_broadcaster','xacro',
    '--build-base',ROOT/'build/controls','--install-base',ROOT/'prefix/controls','--merge-install',
    '--executor','sequential','--event-handlers','console_cohesion+','--cmake-args',*args],env=env,timeout=1500)
status('L07','進行中','ros2_control2.54.4等の独立構築成功。固定Guide構築・active化へ進む。')
