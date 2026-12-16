import hashlib,json,os,signal,subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
BASELINE=Path(json.loads((ROOT/'session.json').read_text())['baseline'])
CANDIDATE=ROOT/'candidate'
def now():return datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    return h.hexdigest()
def env():
    d={k:v for k,v in os.environ.items() if k in ['HOME','USER','LANG','LC_ALL','DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','XAUTHORITY']}
    d.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',XDG_CACHE_HOME=str(ROOT/'cache'))
    return d
def run(label,argv,cwd=None,environment=None,timeout=180,required=True):
    d=ROOT/'evidence'/label;d.mkdir()
    started=now()
    with (d/'stdout.txt').open('x') as out,(d/'stderr.txt').open('x') as err:
        p=subprocess.Popen([str(x) for x in argv],cwd=cwd or ROOT,env=environment or env(),stdout=out,stderr=err,start_new_session=True)
        (d/'owner.json').write_text(json.dumps(dict(pid=p.pid,pgid=p.pid,argv=p.args,started_jst=started),indent=2))
        try:code=p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=8)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
            code=124
    item=dict(label=label,argv=p.args,cwd=str(cwd or ROOT),exit_code=code,started_jst=started,finished_jst=now())
    with (ROOT/'evidence/commands.jsonl').open('a') as f:f.write(json.dumps(item,ensure_ascii=False)+'\n')
    print(json.dumps(item,ensure_ascii=False),flush=True)
    if required:assert code==0,(label,code)
    return code
