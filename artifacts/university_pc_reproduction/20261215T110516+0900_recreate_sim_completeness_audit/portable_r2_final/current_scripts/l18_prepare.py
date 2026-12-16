import difflib,hashlib,json
from ops import ROOT,COGNITIVE,evidence,checkpoint,now
path=COGNITIVE/'l06/viewer.py';before=path.read_text();old="windows = [line for line in tree.splitlines() if re.search(r'\"MuJoCo\\b', line, re.I)]"
new="windows = [line for line in tree.splitlines() if re.search(r'\"MuJoCo\\b', line, re.I) and 'mutter-x11-frames' not in line]"
assert old in before;after=before.replace(old,new);path.write_text(after)
(ROOT/'patches/cognitive_viewer_wayland_frame.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/l06/viewer.py',tofile='b/l06/viewer.py')))
out=evidence('L18','acceptance-01')
plan=dict(created_jst=now(),campaign='acceptance-01',motion_trials=['trial-1','trial-2','trial-3'],rejection_trials=['safety-1'],
 rules='three independent initializations; >=2/3 closed-loop completions; no replacement trials; any physical anomaly stops later motion',
 distance_basis='start-relative world-X delta',physical_criteria=dict(dx_m=[.50,.53],max_y_m=.1,forward_s=8,stop_speed_m_s=.01,freshness_s=.6),
 real_robot_connected=False,p04_authorized=False,known_g04='FAIL retained; natural-language constraint and completed-goal reentry not enforced')
(out/'trial_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2))
files=[p for folder in [COGNITIVE/'l06',COGNITIVE/'l02',ROOT/'scripts'] for p in folder.rglob('*') if p.is_file() and '/build/' not in str(p) and '/mujoco/' not in str(p) and p.suffix in ['.py','.sh','.cc','.h','.yaml','.xml']]
(out/'NATIVE_TRIAL_FREEZE.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT))+'\n' for p in sorted(files)))
checkpoint('L17','PASS','原本parser拒否6/binding3、mailbox正常/重複/古いID/timeout・異常fixture、実LLM拒否3turn・SCENE_CHANGED・dispatch0・回収PASS。G04既知FAIL維持。')
