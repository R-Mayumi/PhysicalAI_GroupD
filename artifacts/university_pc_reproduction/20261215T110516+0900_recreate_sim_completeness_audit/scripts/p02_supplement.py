import csv,json,re,sys
from datetime import datetime
from audit_ops import *
out=ROOT/'evidence/p02_existing_log_supplement';out.mkdir()
trial=BASELINE/'evidence/L22/debug/p02-01-2bcf758d'
impl=BASELINE/'workspaces/DTEAM_GO2_ACTION/evidence/A03_R06/implementation'
run('p02_original_wire_window',['/usr/bin/python3','-B',impl/'wire_check.py',trial,impl.parent.parent/'A03_R05/implementation/analyze.py'])
wire=json.loads((ROOT/'evidence/p02_original_wire_window/stdout.txt').read_text())
obs=[json.loads(x) for x in (trial/'readiness_trace.jsonl').read_text().splitlines()]
rows=list(csv.DictReader((trial/'motion_trace.csv').read_text().splitlines()))
states=[float(x['time_monotonic']) for x in rows if x['event']=='STATE']
window=(obs[0]['observed_mono_ns']/1e9,obs[-1]['observed_mono_ns']/1e9)
in_window=[s for s in states if window[0]<=s<=window[1]]
preceding=[s for s in states if s<=window[0]]
last_before_end=max(s for s in states if s<=window[1])
stop=float(re.search(r'monotonic=([0-9.]+)',(trial/'trace.log').read_text())[1])
terminal=dict(monitor_last_sample_age_s=window[1]-last_before_end,
    recorder_cooperative_stop_mono_s=stop,recorder_last_sample_mono_s=states[-1],recorder_unreturned_tail_s=stop-states[-1],
    completed_receive_gaps_over_0_6_s=[dict(start=a,end=b,gap_s=b-a) for a,b in zip(states,states[1:]) if b-a>.6],
    first_window_edge_s=in_window[0]-window[0],last_window_edge_s=window[1]-in_window[-1],
    max_closed_gap_in_window_s=max(b-a for a,b in zip(in_window,in_window[1:])),window_duration_s=window[1]-window[0])
assert 0<=terminal['monitor_last_sample_age_s']<=.6 and 0<=terminal['recorder_unreturned_tail_s']<=.6
assert not terminal['completed_receive_gaps_over_0_6_s']
for topic in ['rt/lowstate','rt/lowcmd']:
    flow=wire['flows'][topic]
    assert flow['writer_sequence_count']>100 and flow['max_wire_gap_s']<=.6 and 0<=flow['last_edge_s']<=.6
commands=[json.loads(l) for l in (BASELINE/'evidence/commands.jsonl').read_text().splitlines()]
pre=next(x for x in commands if x['loop']=='L22' and x['label']=='implementation_freeze')
trial_command=next(x for x in commands if x['loop']=='L22' and x['label']=='original_debug_entry')
assert pre['finished_jst']<trial_command['started_jst']
standalone=list((BASELINE/'evidence/L22').glob('fingerprints.pre*'))
native_freeze=BASELINE/'evidence/L22/NATIVE_IMPLEMENTATION_FREEZE.sha256'
report=dict(status='PASS_EXISTING_STATIC_METRICS',source_trial=str(trial),new_simulation_runs=0,terminal_gap=terminal,wire_same_window=wire,
    pre_run_fingerprints=dict(standalone_file_exists=bool(standalone),native_implementation_freeze_sha256=sha(native_freeze),freeze_verified_finished_jst=pre['finished_jst'],trial_started_jst=trial_command['started_jst'],
    note='The requested separate fingerprints.pre file was not generated. Existing pre-run native freeze and L13 third-part baseline were verified before execution. This is an audit index, not a newly fabricated historical pre-file.'),
    CPU_observation=dict(source='performance.txt',scope='one lifetime-average ps sample in same P02 trial, before monitor-window acquisition; no continuous CPU series'),
    original_formal_scripts='Not executed: require obsolete WSL timesync conditions and Roy approval; do not run freeze_and_accept.sh as a native non-motion check')
(out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(terminal,indent=2))
