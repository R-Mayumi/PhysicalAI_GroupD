"""Validate inherited native construction and newly received public/provenance tables."""
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import xml.etree.ElementTree as ET
from ops import ROOT,STANDARD,PRIOR,BASE,SIM_PY,CONTRACT_PY,SCHEMA,run,checkpoint,now

for label,name in [('inherited_runtime','RUNTIME_CANDIDATE_MANIFEST.sha256'),('inherited_evidence','EVIDENCE_MANIFEST.sha256')]:
    run('L13',label,['sha256sum','--strict','-c',name],cwd=PRIOR,timeout=180)
references=ROOT.parents[0]/'20261210T183850+0900/references'
provenance=[];public=[];external=[]
for directory,old_name in [('DTEAM_GO2_COGNITIVE','part04'),('DTEAM_GO2_PERCEPTION','part05'),('DTEAM_GO2_ACTION','part06')]:
    package=ROOT/'originals'/directory
    with (package/'SOURCE_PROVENANCE.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            p=package/row['package_path'];actual=hashlib.sha256(p.read_bytes()).hexdigest()
            assert actual==row['sha256'],p
            provenance.append({'package':directory,'path':row['package_path'],'sha256':actual,'source':row['N02_source']})
    with (package/'PUBLIC_REFERENCE.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            p=references/old_name/row['original_name'];data=p.read_bytes()
            blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert hashlib.sha256(data).hexdigest()==row['sha256'] and blob==row['blob'],p
            public.append(dict(row,local_file=str(p),storage='exported fixed source documents, not Git checkouts'))
    with (package/'EXTERNAL_ASSETS.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            relative=row['path_from_workspaces_parent']
            if relative.startswith('DTEAM_GO2_STANDARD/'):
                p=STANDARD/relative.split('/',1)[1]
            else:p=ROOT/'originals'/relative
            actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            external.append(dict(row,native_path=str(p),native_sha256=actual,
                same_as_N02=actual==row['N02_sha256'],interpretation='sources/scene/schema must match; native binaries/entry paths separately inherited and measured'))
(ROOT/'evidence/L13/provenance.json').write_text(json.dumps({'adopted_files':provenance,'public_references':public,'external_assets':external},ensure_ascii=False,indent=2)+'\n')
for p,expected in [(SCHEMA,'cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe'),
                   (STANDARD/'tools/r1_drive.py','6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1')]:
    assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
mem={l.split(':',1)[0]:l.split(':',1)[1].strip() for l in Path('/proc/meminfo').read_text().splitlines()}
versions=[]
for p in (BASE/'conda-meta').glob('*.json'):
    d=json.loads(p.read_text())
    if d['name'] in ['python','cmake','boost-cpp','yaml-cpp','fmt','eigen','ros-humble-rclcpp','ros-humble-rclpy','ros-humble-fastrtps']:
        versions.append({k:d.get(k) for k in ['name','version','build','url','sha256','license']})
facts={'measured_jst':now(),'os_release':Path('/etc/os-release').read_text(),'kernel':platform.uname()._asdict(),
    'cpu':subprocess.check_output(['lscpu'],text=True),'compiler':subprocess.check_output(['g++','--version'],text=True),
    'memory':{k:mem[k] for k in ['MemTotal','MemAvailable','SwapTotal','SwapFree']},'disk':shutil.disk_usage(ROOT)._asdict(),
    'display':{k:os.environ.get(k) for k in ['DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','XDG_SESSION_TYPE']},
    'underlay':str(BASE),'base_versions':versions,'existing_third_part':str(STANDARD),
    'venvs':{n:{'path':str(STANDARD/'envs'/n),'realpath':str((STANDARD/'envs'/n).resolve())} for n in ['go2_sim','go2_contract']}}
(ROOT/'evidence/L13/native_inventory.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2)+'\n')
run('L13','sdk_python_versions',[SIM_PY,'-B','-c','import sys,importlib.metadata as m; print(sys.version,sys.prefix); print({n:m.version(n) for n in ["unitree-sdk2py","mujoco","numpy","glfw","PyOpenGL","cyclonedds"]})'])
run('L13','contract_python_versions',[CONTRACT_PY,'-B','-c','import sys,importlib.metadata as m; print(sys.version,sys.prefix); print({n:m.version(n) for n in ["jsonschema","attrs","referencing","rpds-py"]})'])
pair=json.loads((PRIOR/'evidence/l10_pair_summary.json').read_text());reassessed=[]
for t in pair['trials']:
    v=t['original_verifier'];cleanup=json.loads((PRIOR/f'evidence/l10_trial{t["trial"]}/cleanup.json').read_text())
    passed=v['result']=='PASS' and .5<=v['distance_x_m']<=.53 and v['max_y_m']<=.1 and v['forward_seconds']<=8 and v['stop_max_horizontal_speed_m_s']<=.01 and v['physical_stand_observed'] and t['max_state_gap_s']<=.6 and cleanup['status']=='PASS'
    reassessed.append({'trial':t['trial'],'distance_x_m':v['distance_x_m'],'final_absolute_world_x_m':t['final_world_x_m'],
      'native_instruction_relative_delta_x_pass':passed,'prior_absolute_interpretation_preserved':True,'original_measurement':t['source_run']})
assert all(x['native_instruction_relative_delta_x_pass'] for x in reassessed)
decision={'basis':'Recreate_SIM_20261213: L13 and general instruction explicitly define ΔX=X_end-X_start',
    'basis_file':str(ROOT/'instructions/L13_既設第三部・配布資産照合.md'),
    'basis_sha256':hashlib.sha256((ROOT/'instructions/L13_既設第三部・配布資産照合.md').read_bytes()).hexdigest(),
    'prior_evidence':str(PRIOR/'evidence/l10_pair_summary.json'),'trials':reassessed,
    'ENV-06':'PASS under explicitly supplied start-relative world-X criterion; no new movement',
    'ENV-09':'BLOCKED until team approval/real-node integration','prior_reports_overwritten':False}
(ROOT/'evidence/L13/distance_basis_reevaluation.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2)+'\n')
checkpoint('L13','PASS','3 ZIP/原本151件・採用元133件・公開文書6件・既設manifest一致。新指示ΔXで旧2試行を再評価PASS、再運動なし。')
