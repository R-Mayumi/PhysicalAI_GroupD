"""Append-only per-Loop evidence and owned-process execution for L13-L23."""
from datetime import datetime
from zoneinfo import ZoneInfo
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SESSION=json.loads((ROOT/'session.json').read_text())
STANDARD=Path(SESSION['existing_third_part'])
PRIOR=STANDARD.parents[1]
BASE=Path('/home/scg-hp2/miniforge3/envs/ros_ai')
COGNITIVE=ROOT/'workspaces/DTEAM_GO2_COGNITIVE'
PERCEPTION=ROOT/'workspaces/DTEAM_GO2_PERCEPTION'
ACTION=ROOT/'workspaces/DTEAM_GO2_ACTION'
SCHEMA=STANDARD/'contracts/Go2_共通インターフェース.schema.json'
SIM_PY=STANDARD/'envs/go2_sim/bin/python'
CONTRACT_PY=STANDARD/'envs/go2_contract/bin/python'

def now():return datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()

def clean_env():
    env={k:v for k,v in os.environ.items() if k in {'HOME','USER','LANG','LC_ALL','DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','XAUTHORITY'}}
    env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
        PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_CONFIG_FILE='/dev/null',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',
        XDG_CACHE_HOME=str(ROOT/'cache'),MPLCONFIGDIR=str(ROOT/'cache/matplotlib'))
    return env

def evidence(loop,trial='preflight'):
    p=ROOT/'evidence'/loop/trial;p.mkdir(parents=True,exist_ok=True);return p

def run(loop,label,argv,cwd=None,env=None,timeout=180,required=True,trial='preflight',input=None):
    directory=evidence(loop,trial)
    out=directory/(label+'.stdout.txt');err=directory/(label+'.stderr.txt')
    assert not out.exists() and not err.exists(),(loop,trial,label)
    started=now();pid=None
    with out.open('x') as so,err.open('x') as se:
        try:
            p=subprocess.Popen([str(a) for a in argv],cwd=cwd or ROOT,env=env or clean_env(),
                stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,stdout=so,stderr=se,
                text=True,start_new_session=True)
            pid=p.pid
            with (directory/'owned_processes.jsonl').open('a') as f:
                f.write(json.dumps({'label':label,'pid':pid,'pgid':pid,'started_jst':started,
                  'namespace':{k:os.readlink('/proc/self/ns/'+k) for k in ['user','pid','net']}})+'\n')
            try:p.communicate(input=input,timeout=timeout);code=p.returncode
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
                code=124;se.write('\nTIMEOUT; only owned process group collected\n')
        except OSError as exc:code=127;se.write(str(exc)+'\n')
    record={'loop':loop,'trial':trial,'label':label,'argv':[str(a) for a in argv],
        'cwd':str(cwd or ROOT),'started_jst':started,'finished_jst':now(),'pid':pid,'exit_code':code,
        'stdout':str(out.relative_to(ROOT)),'stderr':str(err.relative_to(ROOT))}
    with (ROOT/'evidence/commands.jsonl').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(record,ensure_ascii=False)+'\n');fcntl.flock(f,fcntl.LOCK_UN)
    print(json.dumps({'loop':loop,'label':label,'exit_code':code}),flush=True)
    if code and required:raise RuntimeError(f'{loop}/{label}: exit={code}; {err}')
    return code,out.read_text(errors='replace'),err.read_text(errors='replace')

def checkpoint(loop,state,detail):
    with (ROOT/'.progress.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=ROOT/'loop_results.json';data=json.loads(p.read_text()) if p.exists() else {}
        data[loop]={'status':state,'detail':detail,'updated_jst':now()}
        p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        (ROOT/'LOOP_STATUS.md').write_text('# Recreate SIM L13〜L23 状態\n\n'
          'Go2実機未接続。既設第三部と受領原本は保全。距離は始点基準ΔX。第六部P04は別途Roy承認なし。\n\n'
          '| Loop | 状態 | 証拠・次工程 |\n|---|---|---|\n'+''.join(
          f'| L{i} | {data.get(f"L{i}",{}).get("status","未検証")} | {data.get(f"L{i}",{}).get("detail","前提照合後に施工・実測")} |\n'
          for i in range(13,24)))
        fcntl.flock(lock,fcntl.LOCK_UN)

def native_env(profile='walk',guide=True):
    script='set -e; source "$1/env/ros.sh"; source "$1/env/dds.sh" "$2"; '
    if profile=='walk':script+='unset FASTRTPS_DEFAULT_PROFILES_FILE FASTDDS_DEFAULT_PROFILES_FILE; '
    if guide:script+='set +u; source "$1/upstream/r9_mujoco_controller_candidate/install_r9/local_setup.bash"; set -u; '
    script+='env -0'
    raw=subprocess.check_output(['bash','--noprofile','--norc','-c',script,'bash',str(STANDARD),profile],env=clean_env())
    env=dict(entry.decode().split('=',1) for entry in raw.split(b'\0') if entry)
    if guide:env['LD_LIBRARY_PATH']=str(STANDARD/'r9_sdk2/lib')+':'+env.get('LD_LIBRARY_PATH','')
    env.update(DTEAM_ROS_PYTHON=str(BASE/'bin/python'),DTEAM_ROS_PYTHON_SITE=str(BASE/'lib/python3.10/site-packages'))
    return env
