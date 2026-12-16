import csv,json,os,sys
from pathlib import Path
from ops import ROOT,run,checkpoint
campaign=ROOT/'evidence/L18/acceptance-01';plan=json.loads((campaign/'trial_plan.json').read_text())
mailbox=ROOT/'mailboxes/vulkan-02'
run('L18','trial_freeze',['sha256sum','--strict','-c',campaign/'NATIVE_TRIAL_FREEZE.sha256'],cwd=ROOT,trial=campaign.name)
results=[];abnormal=False
for trial in plan['motion_trials']+plan['rejection_trials']:
    if abnormal and trial.startswith('trial-'):
        results.append(dict(trial=trial,status='BLOCKED',reason='prior physical anomaly; no further motion'));continue
    mode='motion' if trial.startswith('trial-') else 'safety'
    relative='acceptance-01/'+trial
    code,so,se=run('L18',trial,['/usr/bin/python3','-B',ROOT/'scripts/cognitive_trial.py','L18',relative,mode,mailbox],timeout=400,required=False,trial=campaign.name)
    d=campaign/trial
    trace=[json.loads(l) for l in (d/'COGNITIVE_LOOP_TRACE.jsonl').read_text().splitlines()] if (d/'COGNITIVE_LOOP_TRACE.jsonl').exists() else []
    metrics=next((r for r in trace if r['event']=='measured_action_result'),None)
    judgments=[r for r in trace if r['event']=='task_judgment']
    completed=bool(judgments and judgments[-1]['complete'])
    if metrics and (metrics.get('watcher_interruption') or metrics['result'].get('stop_confirmed') is not True or metrics['result']['status']!='SUCCEEDED'):abnormal=True
    if any(r['event'] in ['task_aborted','session_error'] for r in trace) and any(r['event']=='action_execution' for r in trace):abnormal=True
    results.append(dict(trial=trial,mode=mode,code=code,task_complete=completed,physical_anomaly=abnormal,measurement=metrics))
    (campaign/'campaign_progress.json').write_text(json.dumps(dict(results=results,physical_anomaly=abnormal),ensure_ascii=False,indent=2))
    print(trial,'code',code,'task_complete',completed,'physical_anomaly',abnormal,flush=True)
(campaign/'campaign_result.json').write_text(json.dumps(dict(plan=plan,results=results,physical_anomaly=abnormal,completed_motion_trials=sum(r.get('task_complete',False) for r in results),p04_run=False),ensure_ascii=False,indent=2))
