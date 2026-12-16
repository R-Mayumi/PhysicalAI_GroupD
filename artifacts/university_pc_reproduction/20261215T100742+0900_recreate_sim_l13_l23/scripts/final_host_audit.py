"""Read-only host check filtered to this task's namespace inodes and owned commands."""
import json,os,subprocess
from pathlib import Path
from ops import ROOT,evidence
out=evidence('L23','host-audit-01');namespaces=set();nsfiles=[]
for p in (ROOT/'evidence').rglob('isolation.json'):
    d=json.loads(p.read_text());namespaces.update(d['child'].values());nsfiles.append(str(p.relative_to(ROOT)))
for p in (ROOT/'evidence/L22/debug').glob('*/namespace.log'):
    for line in p.read_text().splitlines():
        if line.startswith(('inner=','inner_pid=')):namespaces.add(line.split('=',1)[1])
for p in (ROOT/'evidence/L21').glob('*/namespace.log'):
    values=p.read_text().split()
    if len(values)==2 and all(x.isdigit() for x in values):namespaces.update(['net:['+values[0]+']','pid:['+values[1]+']'])
residual=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit():continue
    try:
        found={kind:os.readlink(p/'ns'/kind) for kind in ['net','pid','user']}
        if set(found.values())&namespaces:residual.append(dict(pid=int(p.name),namespaces=found,comm=(p/'comm').read_text().strip()))
    except (OSError,PermissionError):pass
sockets=subprocess.check_output(['ss','-H','-lntp'],text=True)
port=[line for line in sockets.splitlines() if ':19677 ' in line]
report=dict(status='PASS' if not residual and not port else 'FAIL',namespace_sources=nsfiles,owned_namespace_inodes=sorted(namespaces),residual_processes=residual,llm_port_19677_listeners=port)
(out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(status=report['status'],residual_processes=len(residual),llm_listeners=len(port))))
assert report['status']=='PASS'
