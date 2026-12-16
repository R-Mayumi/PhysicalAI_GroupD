import csv,json,re,math
from ops import ROOT,evidence
trial=ROOT/'evidence/L18/acceptance-01/trial-1';out=evidence('L18','failure-analysis-01')
events=[json.loads(l) for l in (trial/'COGNITIVE_LOOP_TRACE.jsonl').read_text().splitlines()]
measurement=next(x for x in events if x['event']=='measured_action_result');m=measurement['metrics']
rows=list(csv.DictReader((trial/'motion_trace.csv').read_text().splitlines()));states=[r for r in rows if r['event']=='STATE'];inputs=[r for r in rows if r['event']=='INPUT']
walking=(trial/'walking_test.log').read_text();start=tuple(map(float,re.search(r'START_XYZ = \(([^)]*)\)',walking)[1].split(',')))
positive=[r for r in inputs if float(r['ly'])>0];t0=float(positive[0]['time_monotonic']);t1=float(positive[-1]['time_monotonic'])
max_row=max((r for r in states if float(r['time_monotonic'])>=t0),key=lambda r:float(r['x']))
maximum=float(max_row['x'])-start[0]
delta=m['distance_x_m'];assert delta<.50 and measurement['result']['status']=='FAILED'
summary=dict(status='FAIL',criterion='unchanged fixed skill final measured ROS odometer deltaX >= 0.50m',
  final_delta_x_m=delta,lower_limit_m=.5,shortfall_m=.5-delta,shortfall_mm=(.5-delta)*1000,
  maximum_trace_delta_x_m=maximum,settling_back_from_trace_max_m=maximum-delta,
  stop_confirmed=measurement['result']['stop_confirmed'],physical_stand=m['physical_stand_observed'],max_y_m=m['max_y_m'],forward_seconds=m['forward_seconds'],terminal_max_speed_m_s=m['stop_max_horizontal_speed_m_s'],watchdog_interruption=measurement['watcher_interruption'],
  fixed_skill_exit=measurement['process_exit'],task_complete=any(x['event']=='task_judgment' and x['complete'] for x in events),
  facts='TARGET_REACHED occurred before settling; after neutral/stand final DeltaX fell below lower bound. Other numerical and physical stop criteria passed.',
  causal_limit='One precommitted native trial does not isolate numerical integration, scheduling, estimator or control transients. No causal claim from GPU timing alone.',
  changes_for_pass=[],retries=0,remaining_motion_trials='BLOCKED after first failure; no replacement trial',source=str(trial))
(out/'result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False))
