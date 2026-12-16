"""Seal immutable evidence snapshots; leave live checkpoints appendable for a later resume."""
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from ops import ROOT, STANDARD

workspace=ROOT.parents[2]
project_docs=[workspace/'UNIVERSITY_PC_REPRODUCTION_REPORT.md',
    *[workspace/'docs/university_pc_reproduction'/name for name in ['README.md','UNIVERSITY_PC_REPRODUCTION_REPORT.md','MISSING_ITEMS_AND_OPEN_QUESTIONS.md','LOOP_STATUS.md']]]
missing=[]
for p in project_docs:
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        target=target.strip().strip('<>')
        if target.startswith(('https://','http://','#','mailto:')):continue
        target=target.split('#',1)[0]
        if not (p.parent/target).resolve().exists():missing.append({'document':str(p),'target':target})
assert not missing,missing
assert len(list((ROOT/'reports').glob('L??_REPORT.md')))==12
diff=subprocess.run(['git','diff','--check'],cwd=workspace,capture_output=True,text=True)
assert diff.returncode==0,diff.stdout+diff.stderr
final_docs=ROOT/'evidence/project_docs_final';final_docs.mkdir()
for p in project_docs:
    dest=final_docs/p.relative_to(workspace);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
checkpoints=ROOT/'evidence/final_checkpoint_snapshot';checkpoints.mkdir()
for p in [ROOT/'LOOP_STATUS.md',ROOT/'loop_results.json',ROOT/'evidence/commands.jsonl']:
    shutil.copy2(p,checkpoints/p.name)
validation={'local_markdown_links':'PASS','loop_reports':12,'git_diff_check':'PASS',
    'scope':'project docs/12 Loop handover; formal physical outcomes remain in native_acceptance_matrix.json',
    'checked_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()}
(ROOT/'evidence/document_validation.json').write_text(json.dumps(validation,indent=2)+'\n')

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def regular_files(base):
    result=[]
    if base.is_file() and not base.is_symlink():return [base]
    if not base.is_dir() or base.is_symlink():return []
    for parent,dirs,files in os.walk(base,followlinks=False):
        dirs[:]=[d for d in dirs if d not in ['__pycache__','.git'] and not (Path(parent)/d).is_symlink()]
        for name in files:
            p=Path(parent)/name
            if p.is_file() and not p.is_symlink() and p.suffix!='.pyc':result.append(p)
    return result

runtime_paths=[ROOT/'prefix',STANDARD/'r9_sdk2',STANDARD/'r9_mujoco_cpp',
    STANDARD/'upstream/r9_mujoco_controller_candidate/install_r9',STANDARD/'env',STANDARD/'tools',STANDARD/'contracts',
    STANDARD/'PhysicalAI_GroupD/simulation',*[STANDARD/name for name in ['SIM_START.sh','SIM_STOP.sh','SIM_VERIFY.sh']]]
runtime_files=sorted({p for base in runtime_paths for p in regular_files(base)})
runtime_manifest=ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256'
with runtime_manifest.open('x') as f:
    for p in runtime_files:f.write(sha(p)+'  '+str(p.relative_to(ROOT))+'\n')
links=[]
for base in runtime_paths+[STANDARD/'envs']:
    if not base.is_dir():continue
    for parent,dirs,files in os.walk(base,followlinks=False):
        for name in dirs+files:
            p=Path(parent)/name
            if p.is_symlink():links.append({'path':str(p.relative_to(ROOT)),'target':os.readlink(p)})
        dirs[:]=[d for d in dirs if not (Path(parent)/d).is_symlink() and d not in ['.git','__pycache__']]
(ROOT/'evidence/runtime_symlinks.json').write_text(json.dumps(links,ensure_ascii=False,indent=2)+'\n')
excluded={ROOT/'evidence/commands.jsonl',ROOT/'evidence/manifest_verification.json',ROOT/'evidence/final_handover.json'}
evidence_files=sorted({p for base in [ROOT/'instructions',ROOT/'reports',ROOT/'patches',ROOT/'scripts',ROOT/'evidence',STANDARD/'evidence']
    for p in regular_files(base) if p not in excluded} | {ROOT/'session.json',ROOT/'REBUILD_AND_OPERATE.md',runtime_manifest})
manifest=ROOT/'EVIDENCE_MANIFEST.sha256'
with manifest.open('x') as f:
    for p in evidence_files:f.write(sha(p)+'  '+str(p.relative_to(ROOT))+'\n')

# Verification records are deliberately outside the sealed input set to avoid recursive hashes.
verified=[]
for p,count in [(runtime_manifest,len(runtime_files)),(manifest,len(evidence_files))]:
    proc=subprocess.run(['sha256sum','--strict','-c',p.name],cwd=ROOT,capture_output=True,text=True)
    assert proc.returncode==0,proc.stderr+proc.stdout[-3000:]
    verified.append({'manifest':p.name,'manifest_sha256':sha(p),'files':count,'exit_code':proc.returncode,
                     'verified_ok_lines':sum(line.endswith(': OK') for line in proc.stdout.splitlines())})
record={'status':'PASS','checked_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),'manifests':verified,
        'appendable_files_excluded':['LOOP_STATUS.md','loop_results.json','evidence/commands.jsonl'],
        'immutable_checkpoint_snapshot':'evidence/final_checkpoint_snapshot',
        'closing_records_excluded':['evidence/manifest_verification.json','evidence/final_handover.json']}
(ROOT/'evidence/manifest_verification.json').write_text(json.dumps(record,indent=2)+'\n')
handover={'finished_jst':record['checked_jst'],'overall':'BLOCKED','bundled_SIM_VERIFY':'2/2 PASS',
 'absolute_world_x':'2/2 FAIL; clarification pending','ENV-09':'BLOCKED; team approval and real-node integration unverified',
 'project_report':str(workspace/'docs/university_pc_reproduction/UNIVERSITY_PC_REPRODUCTION_REPORT.md'),
 'workspace':str(STANDARD),'evidence_manifest':verified[1],'runtime_manifest':verified[0],
 'process_cleanup':'13 recorded isolation cases drained; task-owned processes0',
 'physical_robot_operations':0,'GitHub_push':False}
(ROOT/'evidence/final_handover.json').write_text(json.dumps(handover,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','runtime_files':len(runtime_files),'evidence_files':len(evidence_files),
 'manifests':verified,'overall':'BLOCKED: coordinate criterion and ENV-09'},ensure_ascii=False,indent=2))
