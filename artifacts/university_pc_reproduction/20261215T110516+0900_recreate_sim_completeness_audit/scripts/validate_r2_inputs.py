import ast,json
from audit_ops import *
bundle=ROOT/'portable_r2_final';smoke=ROOT/'bootstrap_r2_final'
standard=json.loads((BASELINE/'session.json').read_text())['existing_third_part']
run('r2_final_bootstrap',['/usr/bin/python3','-B',bundle/'bootstrap_native.py','--bundle',bundle,'--destination',smoke,'--third-root',standard,'--ros-prefix','/home/scg-hp2/miniforge3/envs/ros_ai'],timeout=120)
run('r2_source_verify',['bash',smoke/'RECREATE_SIM.sh','verify-assets'],timeout=60)
assert json.loads((smoke/'loop_results.json').read_text())=={}
assert not list((smoke/'evidence').rglob('*.status'))
changes=json.loads((bundle/'R2_CHANGESET.json').read_text())['changes']
for row in changes:
    expected=(CANDIDATE/row['path']).read_text().replace(str(CANDIDATE),str(smoke))
    actual=(smoke/row['path']).read_text()
    assert actual==expected,row['path']
    if row['path'].endswith('.py'):compile(actual,row['path'],'exec')
    if row['path'].endswith('.sh'):assert __import__('subprocess').call(['bash','-n',str(smoke/row['path'])])==0
(ROOT/'evidence/r2_input_validation.json').write_text(json.dumps(dict(status='PASS',bundle=str(bundle),source_input_manifest_verified=True,updates=len(changes),copied_measured_pass_statuses=0,N01_actual_hardware='unverified'),indent=2))
run('r2_portable_archive',['tar','-czf',ROOT/'N01_RECREATE_NATIVE_INPUTS_R2.tar.gz','-C',ROOT,'portable_r2_final'],timeout=180)
archive=ROOT/'N01_RECREATE_NATIVE_INPUTS_R2.tar.gz';value=sha(archive)
(ROOT/'N01_RECREATE_NATIVE_INPUTS_R2.tar.gz.sha256').write_text(value+'  '+archive.name+'\n')
(ROOT/'evidence/r2_portable_archive.json').write_text(json.dumps(dict(path=str(archive),bytes=archive.stat().st_size,sha256=value,GGUF_included=False),indent=2))
print(json.dumps(dict(status='PASS',archive_sha256=value)))
