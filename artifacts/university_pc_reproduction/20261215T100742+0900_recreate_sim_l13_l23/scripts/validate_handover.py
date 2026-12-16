import ast,hashlib,json,subprocess,sys
from ops import ROOT,STANDARD,BASE,COGNITIVE,PERCEPTION,ACTION,run,evidence
out=evidence('L23','handover-check-01')
compiled=[]
for folder in [ROOT/'scripts',ACTION/'src',PERCEPTION/'src',COGNITIVE/'l06',COGNITIVE/'l02']:
    for p in folder.rglob('*.py'):
        if any(x in p.parts for x in ['build','mujoco']):continue
        compile(p.read_bytes(),str(p),'exec');compiled.append(str(p.relative_to(ROOT)))
for p in [ROOT/'RECREATE_SIM.sh',COGNITIVE/'l06/stage/tools/sim_session.sh',PERCEPTION/'src/isolated.sh',ACTION/'tests/run_isolated.sh',ACTION/'evidence/A03_R04/implementation/p01.sh',ACTION/'evidence/A03_R06/implementation/run_trial.sh',ACTION/'evidence/A03_R06/implementation/supervisor.sh']:
    assert subprocess.call(['bash','-n',str(p)])==0
run('L23','ordinary_entry_status',['bash',ROOT/'RECREATE_SIM.sh'],trial=out.name)
code,_,_=run('L23','p04_guard',['bash',ROOT/'RECREATE_SIM.sh','p04-readiness'],required=False,trial=out.name);assert code==42
smoke=ROOT/'portable_layout_smoke'
assert json.loads((smoke/'loop_results.json').read_text())=={}
assert json.loads((smoke/'reports/P04_READINESS.json').read_text())['status']=='BLOCKED'
assert not list((smoke/'evidence').rglob('*.status'))
run('L23','portable_layout_status',['bash',smoke/'RECREATE_SIM.sh'],trial=out.name)
run('L23','portable_manifest',['sha256sum','--strict','-c',ROOT/'portable/MANIFEST.sha256'],cwd=ROOT/'portable',trial=out.name)
records=[json.loads(l) for l in (ROOT/'evidence/commands.jsonl').read_text().splitlines()]
(out/'result.json').write_text(json.dumps(dict(status='PASS',compiled_python_files=len(compiled),shell_syntax_files=7,ordinary_entry_status=0,p04_guard_expected_exit=42,
    portable_files=1674,portable_layout='fresh root prepared; no measured PASS copied',N01_actual_build='unverified',commands_index_records=len(records)),indent=2))
(out/'engineering_corrections.json').write_text(json.dumps([
 dict(stage='prepare_native',issue='A01 fixture directory already exists',resolution='Preserved the received examples, checked identical hashes, made path-port edits idempotent; no generated example replaced originals.'),
 dict(stage='P01 initial launch',issue='Output parent directory absent; mkdir failed before namespace/ROS',resolution='Created only the new evidence parent, retained p01-02 logs; no physical activity occurred.'),
 dict(stage='progress_checks',issue='Fixture glob also matched fixture-entry log directory',resolution='Selected the actual fixture directory by its exit_code file; original tests unchanged.'),
 dict(stage='L17 safety-01/02',issue='Composite symlink logical root mismatch in ROS and then DDS entry',resolution='Two real-path wrappers; safety-03 passed. Failed logs/namespace exit retained.'),
 dict(stage='L15 initial metadata',issue='Archive build inherited parent repository version',resolution='Recorded verified archive full commit in metadata only; rebuilt and retained both runs.'),
 dict(stage='L18/L20 acceptance',issue='Measured distance below lower bound / incomplete model response',resolution='No numerical/prompt/skill/model changes and no replacement acceptance trials.')],ensure_ascii=False,indent=2))
print(json.dumps(dict(status='PASS',python_files=len(compiled),p04_exit=42,portable_files=1674)))
