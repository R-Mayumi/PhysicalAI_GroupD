"""Read-only configuration and critical asset fingerprints around future P02 runs."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from ops import ROOT,STANDARD,ACTION
phase,label=sys.argv[1:];assert phase in ['pre','after'] and all(c.isalnum() or c in '-_' for c in label)
out=ROOT/'evidence/L22/preflight'/label;out.mkdir(parents=True,exist_ok=True)
files=[*(ACTION/'src').glob('*.py'),*(ACTION/'evidence/A03_R06/implementation').glob('*'),ROOT/'scripts/native_env.sh',ROOT/'scripts/native_entry.py',ROOT/'scripts/llm_host.py']
mandatory=[STANDARD/n for n in ['contracts/Go2_共通インターフェース.schema.json','tools/r1_drive.py','env/ros.sh','env/dds.sh','r9_mujoco_cpp/simulate_r9/build/unitree_mujoco','r9_mujoco_cpp/simulate_r9/config.yaml','r9_mujoco_cpp/unitree_robots/go2/scene.xml','r9_mujoco_cpp/unitree_robots/go2/go2.xml','r9_mujoco_cpp/mujoco-3.3.6/lib/libmujoco.so.3.3.6']]
assert all(p.is_file() for p in mandatory),[str(p) for p in mandatory if not p.is_file()]
files += mandatory
controllers=list((STANDARD/'upstream/r9_mujoco_controller_candidate/install_r9').rglob('*.so'))
assert any(p.name=='libunitree_guide_controller.so' for p in controllers)
files += controllers
files += list((STANDARD/'r9_mujoco_cpp/unitree_robots/go2').rglob('*.obj'))
values={}
for path in sorted(set(files)):
    if not path.is_file():continue
    values[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
assert values and str(STANDARD/'tools/r1_drive.py') in values
config={}
for name,argv in [('ntp',['timedatectl','show','-p','NTP','-p','NTPSynchronized','-p','CanNTP']),('service',['systemctl','show','systemd-timesyncd.service','-p','ActiveState','-p','SubState','-p','ActiveEnterTimestampMonotonic'])]:
    result=subprocess.run(argv,capture_output=True,text=True,timeout=5);config[name]=dict(argv=argv,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)
    assert result.returncode==0,'Clock configuration cannot be recorded; do not start P02.'
clocksource=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip()
report=dict(phase=phase,label=label,measured_jst=datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),monotonic_ns=time.monotonic_ns(),realtime_ns=time.time_ns(),clocksource=clocksource,configuration=config,sha256=values,service_or_time_changes=False)
name=out/('fingerprints.'+phase+'.json');assert not name.exists();name.write_text(json.dumps(report,indent=2))
with (out/('fingerprints.'+phase+'.sha256')).open('x') as f:f.write(''.join(value+'  '+key+'\n' for key,value in values.items()))
if phase=='after':
    previous=json.loads((out/'fingerprints.pre.json').read_text());assert previous['sha256']==values,'Critical asset fingerprints changed.'
print(json.dumps(dict(phase=phase,label=label,files=len(values),changes=0 if phase=='after' else None)))
