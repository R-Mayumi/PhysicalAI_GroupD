import json
import os
from pathlib import Path
import signal
import subprocess
import time
from ops import ROOT, STANDARD, OLD, UNDERLAY, run, clean_env, status
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
env=clean_env();env.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1')
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [STANDARD/'r9_sdk2/lib',
    STANDARD/'r9_mujoco_cpp/mujoco-3.3.6/lib',ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib'])
build=STANDARD/'r9_mujoco_cpp/simulate_r9/build'
(out/'display_environment.json').write_text(json.dumps({k:env.get(k) for k in ['DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR']},indent=2)+'\n')
with (out/'simulator.stdout.txt').open('x') as so,(out/'simulator.stderr.txt').open('x') as se:
    sim=subprocess.Popen(['stdbuf','-oL','-eL',str(build/'unitree_mujoco'),'-r','go2','-s','scene.xml'],cwd=build,env=env,
                         stdout=so,stderr=se,start_new_session=True)
    try:
        time.sleep(2)
        assert sim.poll() is None,('Simulator startup failed',sim.returncode)
        run('l06_fixed_scene_observation',[OLD/'workspaces/DTEAM_GO2_STANDARD/envs/go2_sim/bin/python','-B',ROOT/'scripts/l06_probe_observer.py'],timeout=15)
    finally:
        if sim.poll() is None:os.killpg(sim.pid,signal.SIGTERM)
        try:code=sim.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(sim.pid,signal.SIGKILL);code=sim.wait(timeout=3)
    (out/'termination.json').write_text(json.dumps({'returncode':code,'requested_signal':'SIGTERM',
        'reason':'original Simulator has perpetual bridge thread; distributed stop uses SIGTERM',
        'forced_kill':code==-9},indent=2)+'\n')
assert code in (0,-signal.SIGTERM),code
status('L06','PASS','MuJoCo3.3.6 C++固定scene起動、SDK LowState/Sport各30件以上・12関節/IMU有限。配布停止方式SIGTERMで回収。受動試験で立位判定なし。')
