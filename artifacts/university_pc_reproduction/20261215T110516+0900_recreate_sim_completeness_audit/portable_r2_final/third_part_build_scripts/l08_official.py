import json
from ops import ROOT, STANDARD, run, clean_env, status
before=set((STANDARD/'evidence/S04/official_runs').glob('*')) if (STANDARD/'evidence/S04/official_runs').exists() else set()
code,stdout,stderr=run('l08_r7_official', ['bash',STANDARD/'PhysicalAI_GroupD/simulation/GO2_VERIFY.sh'],env=clean_env(),timeout=90,required=False)
after=set((STANDARD/'evidence/S04/official_runs').glob('*'))
assert len(after-before)==1
out=(after-before).pop()
(ROOT/'evidence/l08_official_run.json').write_text(json.dumps({'run':str(out),'exit_code':code,
    'status':(out/'status.txt').read_text().strip()},indent=2)+'\n')
assert code==0 and 'R7-H_VERIFY_PASS' in stdout,(code,stdout[-2000:],stderr[-1000:])
status('L08','PASS','R7公式入口のSDK LowState・ROS LowState・ROS SportModeState各3件以上を確認。L07のactive/有限状態と合わせENV-03/04成立。')
