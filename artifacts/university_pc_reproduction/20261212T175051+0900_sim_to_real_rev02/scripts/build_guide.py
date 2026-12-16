"""Build fixed Guide sources without changing gains, state machine, or physics."""
from ops import ROOT, STANDARD, UNDERLAY, run, status
from control_env import build_env, cmake_args
env=build_env();sdk=STANDARD/'r9_sdk2'
source=STANDARD/'upstream/r9_mujoco_controller_candidate'
args=[x for x in cmake_args() if not x.startswith('-DCMAKE_CXX_FLAGS=')]
args+=['-DCMAKE_CXX_FLAGS=-I'+str(ROOT/'prefix/native_dev/usr/include')+' -include stdexcept',
       '-DCMAKE_EXE_LINKER_FLAGS=-L'+str(ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu'),
       '-Dament_cmake_gen_version_h_DIR='+str(ROOT/'prefix/control_deps/share/ament_cmake_gen_version_h/cmake')]
run('l07_guide_build',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/guide','build',
    '--base-paths',source,'--packages-up-to','unitree_guide_controller','hardware_unitree_mujoco','go2_description','keyboard_input',
    '--build-base',ROOT/'build/guide','--install-base',source/'install_r9',
    '--merge-install','--executor','sequential','--event-handlers','console_cohesion+','--cmake-args',*args],env=env,timeout=1500)
status('L07','進行中','固定Guide6 package構築成功。隔離内load/configure/activateと12関節状態を確認する。')
