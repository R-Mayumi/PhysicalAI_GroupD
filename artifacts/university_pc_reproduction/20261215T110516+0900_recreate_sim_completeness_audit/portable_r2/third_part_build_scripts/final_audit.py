"""Read-only preservation and acceptance audit; writes only this session's evidence."""
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from ops import ROOT, STANDARD, OLD, UNDERLAY, run, clean_env

cases=['l01_l03_l12_host','l03_retry01','l04_fast_v2','l04_cyclone_v3','l05_isolated',
       'l06_cpp_simulator','l07_active_retry01','l08_r7_official','l09_viewer_normal',
       'l10_trial1','l10_trial2','l11_viewer_restart','l12_final_contract']
cleanup={}
for case in cases:
    data=json.loads((ROOT/'evidence'/case/'cleanup.json').read_text())
    assert data['status']=='PASS' and not data['processes'] and not data['tcp_udp_listeners'].strip(),case
    cleanup[case]={'status':data['status'],'execution_code':data['exit_code']}
(ROOT/'evidence/final_isolation_cleanup_audit.json').write_text(json.dumps(cleanup,indent=2)+'\n')
run('final_old_B_manifest',['sha256sum','--strict','-c','EVIDENCE_MANIFEST.sha256'],cwd=OLD,timeout=180)
run('final_fixed_assets',['sha256sum','--strict','-c','sources/FIXED_ASSETS.sha256'])
for name in ['unitree_ros2','unitree_mujoco','unitree_sdk2','r9_mujoco_controller_candidate']:
    run('final_unchanged_'+name,['git','-C',STANDARD/'upstream'/name,'diff','--exit-code'])
runtime=[]
for line in (STANDARD/'sources/RUNTIME_ENTRIES.sha256').read_text().splitlines():
    expected,relative=line.split(None,1);relative=relative.lstrip('* ')
    p=STANDARD/relative
    actual=hashlib.sha256(p.read_bytes()).hexdigest()
    runtime.append({'path':relative,'expected_original_sha256':expected,'native_sha256':actual,'original_match':expected==actual})
changed={r['path'] for r in runtime if not r['original_match']}
assert changed <= {'env/ros.sh','PhysicalAI_GroupD/simulation/GO2_VERIFY.sh'},changed
(ROOT/'evidence/runtime_entry_port_audit.json').write_text(json.dumps(runtime,ensure_ascii=False,indent=2)+'\n')
inventory=[]
for repo in sorted((ROOT/'dependency_sources').iterdir()):
    packages=[]
    for p in sorted(repo.rglob('package.xml')):
        e=ET.parse(p).getroot()
        packages.append({'name':e.findtext('name'),'version':e.findtext('version'),
                         'licenses':[c.text for c in e.findall('license')],'file':str(p.relative_to(ROOT))})
    record={'source_directory':str(repo.relative_to(ROOT)),'packages':packages}
    if (repo/'.git').is_dir():
        record['commit']=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
        record['remote']=subprocess.check_output(['git','-C',str(repo),'remote','get-url','origin'],text=True).strip()
    inventory.append(record)
base=[]
for p in sorted((UNDERLAY/'conda-meta').glob('*.json')):
    m=json.loads(p.read_text())
    if m['name'] in ['python','cmake','boost-cpp','fmt','eigen','yaml-cpp','ros-humble-rclpy','ros-humble-rclcpp',
                     'ros-humble-fastrtps','ros-humble-rmw-fastrtps-cpp','ros-humble-cyclonedds','ros-humble-rmw-cyclonedds-cpp']:
        base.append({k:m.get(k) for k in ['name','version','build','url','sha256','license']})
(ROOT/'evidence/dependency_inventory.json').write_text(json.dumps({'read_only_underlay':str(UNDERLAY),
    'underlay_packages':base,'independent_sources':inventory,'download_manifests':
    [str(p.relative_to(ROOT)) for p in sorted((ROOT/'downloads').glob('*manifest*.json'))]+
    ['downloads/control_dependency_sources.json','downloads/python_native_dependencies.json']},ensure_ascii=False,indent=2)+'\n')

# Only this task's processes; exclude this audit's own ancestry.
ancestors=set();pid=os.getpid()
while pid>0 and pid not in ancestors:
    ancestors.add(pid)
    try:pid=int(Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()[1])
    except (OSError,ValueError):break
owned=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit() or int(p.name) in ancestors:continue
    try:
        if p.stat().st_uid!=os.getuid():continue
        cmd=(p/'cmdline').read_bytes()
        if str(ROOT).encode() in cmd:
            owned.append({'pid':int(p.name),'command':cmd.replace(b'\0',b' ').decode(errors='replace')})
    except (OSError,ProcessLookupError):pass
(ROOT/'evidence/final_owned_processes.json').write_text(json.dumps({'remaining':owned,
    'status':'PASS' if not owned else 'FAIL','scope':'same-user processes referencing this task; completed namespaces separately audited'},indent=2)+'\n')
assert not owned,owned
run('final_host_sockets',['ss','-H','-lntu'],required=False)
run('final_host_ntp',['timedatectl','show','--property=NTP','--property=NTPSynchronized'],required=False)
run('final_host_timesync',['systemctl','show','systemd-timesyncd','--property=ActiveState','--property=SubState'],required=False)
run('final_git_status',['git','status','--short','--branch'],cwd=ROOT.parents[2])
assert not (STANDARD/'.simulation/active').exists()
(ROOT/'evidence/final_audit.json').write_text(json.dumps({'status':'PASS','checked_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),
    'successful_cleanup_cases':len(cleanup),'old_B_manifest':'PASS','fixed_inputs':'PASS','fixed_Git_sources':'PASS',
    'runtime_path_changes':sorted(changed),'owned_processes':0,'active_simulator':False,
    'strict_world_x':'FAIL; user clarification pending','ENV-09':'BLOCKED; no team approval/real-node integration evidence'},ensure_ascii=False,indent=2)+'\n')
