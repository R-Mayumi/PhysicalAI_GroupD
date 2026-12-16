"""Fixed Simulator, only compiler include compatibility and local dependency paths."""
import difflib
import json
import shutil
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, status
source=STANDARD/'r9_mujoco_cpp/simulate_r9'
file=source/'src/joystick/jstest.cc'
before=file.read_text()
shutil.copy2(file,ROOT/'evidence/l06_jstest_original.cc')
after='#include <cstdint>\n'+before
file.write_text(after)
(ROOT/'patches/l06_gcc13_cstdint.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
    fromfile='a/src/joystick/jstest.cc',tofile='b/src/joystick/jstest.cc')))
env=ros_env();cmake=UNDERLAY/'bin/cmake'
includes=[ROOT/'prefix/glfw/usr/include',UNDERLAY/'include']
libs=[ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib']
run('l06_sim_configure',[cmake,'-S',source,'-B',source/'build','-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_PREFIX_PATH='+str(STANDARD/'r9_sdk2')+';'+str(UNDERLAY),
    '-DCMAKE_CXX_FLAGS='+' '.join('-I'+str(p) for p in includes),
    '-DCMAKE_EXE_LINKER_FLAGS='+' '.join('-L'+str(p) for p in libs)],env=env)
run('l06_sim_build',[cmake,'--build',source/'build','--parallel','2'],env=env,timeout=600)
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [STANDARD/'r9_sdk2/lib',source/'mujoco/lib',*libs])
run('l06_sim_ldd',['ldd',source/'build/unitree_mujoco'],env=env)
run('l06_sim_elf',['readelf','-d',source/'build/unitree_mujoco'],env=env)
status('L06','進行中','固定MuJoCo3.3.6 C++ Simulatorをビルド。変更は標準ヘッダー追加と依存パスのみ。隔離内ロード・有限状態・終了を検証する。')
