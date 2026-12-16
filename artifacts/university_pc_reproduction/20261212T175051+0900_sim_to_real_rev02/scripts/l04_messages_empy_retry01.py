"""Independent EmPy3.3.4 shadows incompatible base EmPy4; definitions unchanged."""
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, status
env=ros_env();generated=ROOT/'prefix/rosidl'
env.update(MAKEFLAGS='-j2',CMAKE_BUILD_PARALLEL_LEVEL='2')
env['AMENT_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
env['CMAKE_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
env['PYTHONPATH']=':'.join(str(p) for p in [ROOT/'prefix/python_deps',generated/'lib/python3.10/site-packages'])
run('l04_empy_version',[UNDERLAY/'bin/python','-B','-c','import em; print(em.__file__,em.__version__); assert em.__version__=="3.3.4"'],env=env)
run('l04_unitree_messages_empy_retry01',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/messages_empy_retry01','build',
    '--base-paths',STANDARD/'upstream/unitree_ros2/cyclonedds_ws/src','--packages-select','unitree_api','unitree_go','unitree_hg',
    '--build-base',ROOT/'build/messages_empy_retry01','--install-base',ROOT/'prefix/messages',
    '--merge-install','--executor','sequential','--event-handlers','console_cohesion+',
    '--cmake-args','-DBUILD_TESTING=OFF','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python')],env=env,timeout=900)
status('L04','進行中','公式生成器0.8.1+独立EmPy3.3.4で固定Unitree 3 packageビルド成功。隔離内型試験を行う。')
