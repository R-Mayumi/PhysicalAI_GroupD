"""Prevent old Conda Cyclone headers from shadowing SDK's bundled DDS headers."""
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env
source=STANDARD/'r9_mujoco_cpp/simulate_r9'
env=ros_env();cmake=UNDERLAY/'bin/cmake'
flags='-I'+str(ROOT/'prefix/glfw/usr/include')+' -idirafter '+str(UNDERLAY/'include')
run('l06_sim_configure_retry01',[cmake,'-S',source,'-B',source/'build','-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_PREFIX_PATH='+str(STANDARD/'r9_sdk2')+';'+str(UNDERLAY),
    '-DCMAKE_CXX_FLAGS='+flags,
    '-DCMAKE_EXE_LINKER_FLAGS=-L'+str(ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu')+' -L'+str(UNDERLAY/'lib')],env=env)
run('l06_sim_build_retry01',[cmake,'--build',source/'build','--parallel','2'],env=env,timeout=600)
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [STANDARD/'r9_sdk2/lib',source/'mujoco/lib',
 ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib'])
run('l06_sim_ldd_retry01',['ldd',source/'build/unitree_mujoco'],env=env)
