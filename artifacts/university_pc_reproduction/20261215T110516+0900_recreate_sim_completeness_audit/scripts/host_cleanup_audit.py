import json,os,re,subprocess
from audit_ops import *
sources=[];inodes=set()
for base in [ROOT/'evidence',CANDIDATE/'evidence']:
    for p in base.rglob('isolation.json'):
        data=json.loads(p.read_text());values=data.get('child',data.get('namespaces',{}));inodes.update(values.values());sources.append(str(p))
    for p in base.rglob('namespace.log'):
        text=p.read_text();parts=text.split()
        if len(parts)==2 and all(x.isdigit() for x in parts):inodes.update(['net:['+parts[0]+']','pid:['+parts[1]+']'])
        inodes.update(re.findall(r'^inner(?:_pid)?=((?:net|pid):\[\d+\])$',text,re.M))
residual=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit():continue
    try:
        values={kind:os.readlink(p/'ns'/kind) for kind in ['net','pid','user']}
        if set(values.values())&inodes:residual.append(dict(pid=p.name,namespaces=values,comm=(p/'comm').read_text().strip()))
    except OSError:pass
listeners=[line for line in subprocess.check_output(['ss','-H','-lntp'],text=True).splitlines() if ':19677 ' in line]
models=[]
for p in (CANDIDATE/'evidence/L15').glob('user-*/cleanup.json'):
    data=json.loads(p.read_text());models.append(dict(file=str(p),result=data));assert data['status']=='PASS'
report=dict(status='PASS' if not residual and not listeners else 'FAIL',measured_jst=now(),namespace_sources=sources,residual_processes=residual,llm_listeners=listeners,owned_models=models,additional_Simulator_runs=0,additional_Controller_runs=0,real_robot_connections=0)
(ROOT/'evidence/final_host_cleanup.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(status=report['status'],residual_processes=len(residual),llm_listeners=len(listeners))))
assert report['status']=='PASS'
