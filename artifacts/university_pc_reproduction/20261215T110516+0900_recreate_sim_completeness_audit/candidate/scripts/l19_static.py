"""Four original stationary scenes; independent real ROS transport, no planner/Guide/drive."""
import hashlib,importlib.util,json,math,os,signal,subprocess,sys,time
from pathlib import Path
from ops import ROOT,STANDARD,BASE,PERCEPTION,SIM_PY,CONTRACT_PY,SCHEMA,native_env,clean_env
out=Path(os.environ['RECREATE_ISOLATION_OUTPUT'])
for name in ['sensor','coverage','world_updates','ros_home','ros_logs']:(out/name).mkdir()
env=native_env(guide=False);env.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',ROS_HOME=str(out/'ros_home'),ROS_LOG_DIR=str(out/'ros_logs'))
env['FASTRTPS_DEFAULT_PROFILES_FILE']=str(STANDARD/'env/fastdds-loopback.xml')
procs=[];handles=[]
def spawn(name,argv,environment):
    stream=(out/(name+'.log')).open('x');handles.append(stream)
    p=subprocess.Popen([str(x) for x in argv],env=environment,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
    procs.append((name,p));return p
def wait_file(path,seconds=20):
    end=time.monotonic()+seconds
    while not path.exists():
        assert time.monotonic()<end,str(path)
        assert all(p.poll() is None for _,p in procs),[(n,p.poll()) for n,p in procs]
        time.sleep(.015)
    return json.loads(path.read_text())
try:
    spawn('capture',[BASE/'bin/python','-B','-u',STANDARD/'tools/sim_capture.py',out/'dds.pcap'],env)
    simenv=clean_env();simenv['MUJOCO_GL']='egl'
    spawn('sim',[SIM_PY,'-B','-u',PERCEPTION/'src/simulator.py',PERCEPTION,out],simenv)
    for role in ['subscriber','publisher']:
        spawn(role,[CONTRACT_PY,'-B','-u',PERCEPTION/'src/transport.py',out,SCHEMA,role],env)
    for name in ['sim.ready','topic_graph.json','publisher.ready']:wait_file(out/name)
    observations=[]
    for index in range(1,5):
        (out/f'sample-{index}.request').touch()
        update=wait_file(out/'world_updates'/f'{index}.json')
        observations.append(update)
        deadline=time.monotonic()+2
        while True:
            rows=[json.loads(line) for line in (out/'world.jsonl').read_text().splitlines()]
            if any(x['event']=='expiry' and x['observation_revision']==index for x in rows):break
            assert time.monotonic()<deadline
            time.sleep(.025)
    (out/'done').touch()
    for name,p in procs:
        if name!='capture':assert p.wait(timeout=8)==0,(name,p.returncode)
finally:
    cleanup=[]
    for name,p in reversed(procs):
        if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
        try:code=p.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);code=p.wait(timeout=3)
        cleanup.append(dict(name=name,pid=p.pid,exit=code))
    for h in handles:h.close()
    (out/'owned_cleanup.json').write_text(json.dumps(cleanup,indent=2))
    (out/'remaining_udp.log').write_text(subprocess.check_output(['ss','-H','-uapn'],text=True))
sys.path.insert(0,str(STANDARD/'tools'));from sim_acceptance import capture
sys.path.insert(0,str(PERCEPTION/'src'));from common import ANGLES
def rows(name):return [json.loads(x) for x in (out/name).read_text().splitlines()]
truth=rows('ground_truth.jsonl');obs=rows('observation.jsonl');pub=rows('publisher.jsonl');sub=rows('subscriber.jsonl');world=rows('world.jsonl')
assert len(pub)==len(sub)==5 and all(x['accepted'] for x in sub)
assert sorted(x['sha256'] for x in pub)==sorted(x['sha256'] for x in sub)
def intersect(origin,direction,center,half):
    near,far=0.,math.inf
    for x,d,c,r in zip(origin,direction,center,half):
        if abs(d)<1e-10:
            if abs(x-c)>r:return None
            continue
        a,b=sorted(((c-r-x)/d,(c+r-x)/d));near=max(near,a);far=min(far,b)
        if far<near:return None
    return near if .02<=near<=1.5 else None
summaries=[]
for a,g,u in zip(obs,truth,observations,strict=True):
    assert len(a['rays'])==7 and a['yaw_angles_deg']==list(ANGLES)
    hits=[]
    for ray,origin,direction in zip(a['rays'],g['site_origins_odom_m'],g['site_directions_odom'],strict=True):
        target=intersect(origin,direction,g['center_odom_m'],g['half_size_m'])
        if a['injected_missing']:assert ray['state']=='UNKNOWN' and ray['raw_m'] is None
        elif target is None:assert ray['state']=='NO_HIT' and ray['raw_m']==-1.
        else:
            assert ray['state']=='HIT' and math.isclose(ray['distance_m'],target,abs_tol=1e-7)
            hits.append(ray['yaw_deg'])
    assert u['ros_detection_count']==len(hits) and u['updated_age_ms']<=600
    assert (out/f"mujoco_{g['case']}.png").stat().st_size>2000
    assert any(w['event']=='expiry' and w['observation_revision']==a['revision'] and not w['world']['valid'] for w in world)
    summaries.append(dict(case=g['case'],hits=hits,age_ms=u['updated_age_ms'],rays=[r['state'] for r in a['rays']]))
assert summaries[0]['hits']==[] and 0 in summaries[1]['hits'] and 0 not in summaries[2]['hits'] and summaries[2]['hits'] and summaries[3]['rays']==['UNKNOWN']*7
pcap=capture(out/'dds.pcap');assert pcap['rtps']>0 and not pcap['drops'] and not pcap['non_loopback']
assert not (out/'remaining_udp.log').read_text()
(out/'result.json').write_text(json.dumps(dict(status='PASS',cases=summaries,wire_messages=5,expiry_events=4,pcap=pcap,skill_dispatches=0,Guide_started=False,LLM_started=False),ensure_ascii=False,indent=2))
