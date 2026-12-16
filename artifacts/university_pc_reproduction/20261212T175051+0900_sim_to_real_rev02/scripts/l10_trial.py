"""One independent frozen-skill trial. Record absolute world X as well as displacement."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from ops import ROOT, STANDARD, run, clean_env
trial=sys.argv[1];out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
assert json.loads((ROOT/'loop_results.json').read_text())['L09']['status']=='PASS'
assert not (STANDARD/'.simulation/active').exists()
drive=STANDARD/'tools/r1_drive.py'
assert hashlib.sha256(drive.read_bytes()).hexdigest()=='6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1'
base=STANDARD/'evidence/S06/runs';before=set(base.iterdir())
env=clean_env();env['S07_R1_OBSERVE']='1'
code,stdout,stderr=run('sim_verify',['bash',STANDARD/'SIM_VERIFY.sh'],env=env,timeout=150,required=False)
after=set(base.iterdir());assert len(after-before)==1
folder=(after-before).pop()
original=json.loads((folder/'verification_summary.json').read_text())
with (folder/'motion_trace.csv').open() as f:rows=list(csv.DictReader(f))
states=[r for r in rows if r['event']=='STATE']
assert states
final=states[-1]
world_x=float(final['x'])
max_gap=max(float(b['time_monotonic'])-float(a['time_monotonic']) for a,b in zip(states,states[1:]))
literal_world_x_pass=.50<=world_x<=.53
result={'trial':trial,'source_run':str(folder),'original_exit_code':code,'original_verifier':original,
        'final_world_x_m':world_x,'literal_world_x_0_50_to_0_53':literal_world_x_pass,
        'max_state_gap_s':max_gap,'state_freshness_under_0_6':max_gap<=.6,
        'frozen_skill_sha256':hashlib.sha256(drive.read_bytes()).hexdigest(),
        'strict_instruction_pass':code==0 and original['result']=='PASS' and literal_world_x_pass and max_gap<=.6}
(out/'trial_result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2),flush=True)
# Keep transport/cleanup execution independent of an instruction-versus-skill target-frame discrepancy.
# The strict physical result is recorded above and aggregated without selecting trials.
raise SystemExit(code)
