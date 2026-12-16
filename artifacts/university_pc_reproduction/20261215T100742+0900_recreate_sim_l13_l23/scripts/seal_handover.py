"""Seal stable candidate/evidence files; exclude mutable command indexes and seal logs."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
from ops import ROOT,checkpoint,evidence,now,run
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while block:=f.read(8*1024*1024):h.update(block)
    return h.hexdigest()
assert json.loads((ROOT/'evidence/L23/handover-check-01/result.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/L23/final-audit-01/result.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/L23/host-audit-01/result.json').read_text())['status']=='PASS'
archive=ROOT/'N01_RECREATE_NATIVE_INPUTS.tar.gz';digest=sha(archive)
(ROOT/'N01_RECREATE_NATIVE_INPUTS.tar.gz.sha256').write_text(digest+'  '+archive.name+'\n')
(ROOT/'HANDOVER_ARTIFACTS.json').write_text(json.dumps(dict(created_jst=now(),archive=archive.name,bytes=archive.stat().st_size,sha256=digest,
    portable_manifest='portable/MANIFEST.sha256',portable_files=1674,GGUF_included=False,generated_venvs_or_builds_included=False,
    portable_bootstrap_test='portable_layout_smoke; measured_loop_passes=0',N01_actual_build='unverified'),indent=2))
checkpoint('L23','PASS','引渡しPASS: Loop報告/通常入口/再構築手順/629package lock/source/patch/可搬1674件と新root配置試験・最終保全/残留0。正式P04はRoy承認なしBLOCKED。L18/L20 FAIL維持。')
subprocess.run(['/usr/bin/python3','-B',str(ROOT/'scripts/write_reports.py')],check=True)
checkpoint_dir=evidence('L23','sealed-checkpoint')
for source in [ROOT/'LOOP_STATUS.md',ROOT/'loop_results.json',ROOT/'evidence/commands.jsonl']:
    shutil.copy2(source,checkpoint_dir/source.name)
runtime=[];links=[]
for name in ['scripts','patches','workspaces','prefix','downloads','originals','instructions','portable']:
    for p in sorted((ROOT/name).rglob('*')):
        if '__pycache__' in p.parts:continue
        if p.is_symlink():links.append(dict(path=str(p.relative_to(ROOT)),target=str(p.readlink()),resolved=str(p.resolve()),exists=p.exists(),required_runtime='share/doc' not in str(p)))
        if p.is_file():runtime.append(p)
(ROOT/'RUNTIME_LINKS.json').write_text(json.dumps(links,indent=2))
assert all(x['exists'] for x in links if x['required_runtime']),[x for x in links if not x['exists'] and x['required_runtime']]
runtime.extend(ROOT/n for n in ['RECREATE_SIM.sh','README.md','REBUILD_AND_OPERATE.md','session.json','RUNTIME_LINKS.json','HANDOVER_ARTIFACTS.json','N01_RECREATE_NATIVE_INPUTS.tar.gz','N01_RECREATE_NATIVE_INPUTS.tar.gz.sha256'])
runtime=sorted(set(runtime))
(ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(ROOT))+'\n' for p in runtime))
raw=[]
for folder in [ROOT/'evidence',ROOT/'reports']:
    for p in sorted(folder.rglob('*')):
        if not p.is_file() or p.is_symlink():continue
        if p==ROOT/'evidence/commands.jsonl' or 'seal-verification-01' in p.parts:continue
        raw.append(p)
(ROOT/'EVIDENCE_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(ROOT))+'\n' for p in raw))
seal=evidence('L23','seal-verification-01')
for name in ['RUNTIME_CANDIDATE_MANIFEST.sha256','EVIDENCE_MANIFEST.sha256']:
    code,_,_=run('L23',name.split('.')[0].lower(),['sha256sum','--strict','-c',ROOT/name],cwd=ROOT,trial=seal.name)
    assert code==0
code,_,_=run('L23','ordinary_entry_verify_assets',['bash',ROOT/'RECREATE_SIM.sh','verify-assets'],cwd=ROOT,trial=seal.name);assert code==0
result=dict(status='PASS',sealed_jst=now(),runtime_files=len(runtime),evidence_files=len(raw),runtime_manifest_sha256=sha(ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256'),evidence_manifest_sha256=sha(ROOT/'EVIDENCE_MANIFEST.sha256'),portable_archive_sha256=digest,
    mutable_exclusions=['evidence/commands.jsonl','LOOP_STATUS.md','loop_results.json','seal verification logs'],immutable_checkpoint='evidence/L23/sealed-checkpoint',
    functional_overall='PARTIAL: L18 FAIL; L20 FAIL; sixth formal P04 BLOCKED',handover='PASS')
(seal/'result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
