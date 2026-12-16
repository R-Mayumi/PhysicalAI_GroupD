import json
import subprocess
from ops import ROOT, STANDARD, run, status
status('L10','進行中','同一候補・固定技能の独立2試行を実行。相対距離と絶対世界X、姿勢・停止・鮮度・回収を別々に記録する。')
codes=[]
for n in (1,2):
    label=f'l10_trial{n}'
    code,stdout,stderr=run('pair_'+label,['/usr/bin/python3','-B',ROOT/'scripts/isolated_v2.py','launch',label,
        '/usr/bin/python3','-B',ROOT/'scripts/l10_trial.py',str(n)],timeout=220,required=False)
    codes.append(code)
    print(stdout[-4000:],flush=True)
    if code:print(stderr[-2000:],flush=True)
results=[]
for n in (1,2):
    p=ROOT/f'evidence/l10_trial{n}/trial_result.json'
    results.append(json.loads(p.read_text()) if p.exists() else {'trial':n,'strict_instruction_pass':False,'failure':'trial did not reach complete measurement; see logs'})
summary={'same_candidate_trials':2,'execution_codes':codes,'trials':results,
         'strict_instruction_pass':all(r['strict_instruction_pass'] for r in results)}
(ROOT/'evidence/l10_pair_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
status('L10','PASS' if summary['strict_instruction_pass'] else 'FAIL',
       '固定技能・同一候補の独立2試行。相対距離と絶対世界Xを混同せず、evidence/l10_pair_summary.jsonに全結果を保存。')
raise SystemExit(0 if summary['strict_instruction_pass'] else 1)
