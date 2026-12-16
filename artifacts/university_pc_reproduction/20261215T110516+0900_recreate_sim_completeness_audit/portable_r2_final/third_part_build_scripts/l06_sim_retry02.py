"""Header phase passed; put the matching SDK DDS library before Conda's old DDS."""
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, status
source=STANDARD/'r9_mujoco_cpp/simulate_r9'
env=ros_env();cmake=UNDERLAY/'bin/cmake'
flags='-I'+str(ROOT/'prefix/glfw/usr/include')+' -idirafter '+str(UNDERLAY/'include')
libs=[STANDARD/'r9_sdk2/lib',ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib']
run('l06_sim_configure_retry02',[cmake,'-S',source,'-B',source/'build','-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_PREFIX_PATH='+str(STANDARD/'r9_sdk2')+';'+str(UNDERLAY),'-DCMAKE_CXX_FLAGS='+flags,
    '-DCMAKE_EXE_LINKER_FLAGS='+' '.join('-L'+str(p) for p in libs)],env=env)
run('l06_sim_build_retry02',[cmake,'--build',source/'build','--parallel','2'],env=env,timeout=600)
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [STANDARD/'r9_sdk2/lib',source/'mujoco/lib',*libs[1:]])
run('l06_sim_ldd_retry02',['ldd',source/'build/unitree_mujoco'],env=env)
status('L06','進行中','C++ Simulatorのビルド成功。SDK同梱DDSにheader/linkを統一。隔離内ロード・有限状態・終了を検証する。')
