import json,math,os,signal,subprocess,time
from pathlib import Path
from ops import ROOT,STANDARD,PRIOR,BASE,COGNITIVE,SIM_PY,run,clean_env
out=Path(os.environ['RECREATE_ISOLATION_OUTPUT']);build=COGNITIVE/'l06/stage/r9_mujoco_cpp/observe/build'
env=clean_env();env.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',L02_OBSERVATION=str(out/'state.json'))
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [STANDARD/'r9_sdk2/lib',STANDARD/'r9_mujoco_cpp/mujoco-3.3.6/lib',PRIOR/'prefix/glfw/usr/lib/x86_64-linux-gnu',BASE/'lib'])
samples=[]
with (out/'simulator.stdout').open('x') as so,(out/'simulator.stderr').open('x') as se:
    sim=subprocess.Popen(['stdbuf','-oL','-eL',str(build/'unitree_mujoco'),'-r','go2','-s','l01.xml'],cwd=build,env=env,stdout=so,stderr=se,start_new_session=True)
    (out/'owned_simulator.json').write_text(json.dumps(dict(pid=sim.pid,argv=sim.args)))
    try:
        time.sleep(2);assert sim.poll() is None
        # This unchanged SDK probe is a read-only dependency from the sealed third-part trial.
        run('L16','sdk_feedback',[SIM_PY,'-B',PRIOR/'scripts/l06_probe_observer.py'],trial=out.name,timeout=18)
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            value=json.loads((out/'state.json').read_text());samples.append(value)
            assert all(math.isfinite(v) for k in ['robot','rpy','velocity','half_size'] for v in value[k])
            assert value['revision']>0 and value['available']==1
            assert 0<=(time.monotonic_ns()-value['monotonic_ns'])/1e9<.6
            time.sleep(.075)
        (out/'observation_samples.json').write_text(json.dumps(samples,indent=2))
        assert len({v['revision'] for v in samples})>=20 and samples[-1]['sim_time_s']>samples[0]['sim_time_s']
    finally:
        if sim.poll() is None:os.killpg(sim.pid,signal.SIGTERM)
        try:code=sim.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(sim.pid,signal.SIGKILL);code=sim.wait(timeout=3)
(out/'result.json').write_text(json.dumps(dict(status='PASS' if code in [0,-15] else 'FAIL',simulator_exit=code,
    positive_inputs=0,skill_dispatches=0,samples=len(samples),observer='received fourth-specific C++ l02_observer',fixed_skill=str(STANDARD/'tools/r1_drive.py')),indent=2))
assert code in [0,-15]
