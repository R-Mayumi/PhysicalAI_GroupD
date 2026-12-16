"""Retry unchanged ROS generator/message builds outside sandbox's subprocess limits."""
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, status
env=ros_env()
env.update(CC='/usr/bin/gcc',CXX='/usr/bin/g++',MAKEFLAGS='-j2',CMAKE_BUILD_PARALLEL_LEVEL='2')
colcon=[UNDERLAY/'bin/python','-B','-m','colcon']
generated=ROOT/'prefix/rosidl'
run('l04_generator_build_host',colcon+['--log-base',ROOT/'log/rosidl_host','build',
    '--base-paths',ROOT/'dependency_sources/rosidl_dds','--build-base',ROOT/'build/rosidl_host',
    '--install-base',generated,'--merge-install','--executor','sequential','--event-handlers','console_cohesion+',
    '--cmake-args','-DBUILD_TESTING=OFF','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python')],env=env,timeout=180)
env['AMENT_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
env['CMAKE_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
env['PYTHONPATH']=str(generated/'lib/python3.10/site-packages')
run('l04_unitree_messages_build_host',colcon+['--log-base',ROOT/'log/messages_host','build',
    '--base-paths',STANDARD/'upstream/unitree_ros2/cyclonedds_ws/src',
    '--packages-select','unitree_api','unitree_go','unitree_hg',
    '--build-base',ROOT/'build/messages_host','--install-base',ROOT/'prefix/messages',
    '--merge-install','--executor','sequential','--event-handlers','console_cohesion+',
    '--cmake-args','-DBUILD_TESTING=OFF','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python')],env=env,timeout=900)
status('L04','進行中','公式生成器0.8.1と固定3 Message packageのビルド成功。型・serializeと隔離内送受信を検証する。')
