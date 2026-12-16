"""Build received fourth-specific observer without touching inherited third part."""
from ops import ROOT,STANDARD,PRIOR,BASE,COGNITIVE,run,native_env
source=COGNITIVE/'l06/stage/r9_mujoco_cpp/observe'
(source/'mujoco').symlink_to(STANDARD/'r9_mujoco_cpp/mujoco-3.3.6',target_is_directory=True)
env=native_env();flags='-I'+str(PRIOR/'prefix/glfw/usr/include')+' -idirafter '+str(BASE/'include')
libs=[STANDARD/'r9_sdk2/lib',PRIOR/'prefix/glfw/usr/lib/x86_64-linux-gnu',BASE/'lib']
run('L16','configure',[BASE/'bin/cmake','-S',source,'-B',source/'build','-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_PREFIX_PATH='+str(STANDARD/'r9_sdk2')+';'+str(BASE),'-DCMAKE_CXX_FLAGS='+flags,
    '-DCMAKE_EXE_LINKER_FLAGS='+' '.join('-L'+str(p) for p in libs)],env=env)
run('L16','build',[BASE/'bin/cmake','--build',source/'build','--target','unitree_mujoco','--parallel','2'],env=env,timeout=900)
env['LD_LIBRARY_PATH']=str(source/'mujoco/lib')+':'+env['LD_LIBRARY_PATH']
run('L16','ldd',['ldd',source/'build/unitree_mujoco'],env=env)
run('L16','elf',['readelf','-d',source/'build/unitree_mujoco'],env=env)
