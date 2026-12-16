import ast,json,subprocess,sys
from audit_ops import *
mode=sys.argv[1];d=ROOT/'evidence'/('lifecycle_'+mode);d.mkdir()
fixture=CANDIDATE/'evidence/L22/debug/p02-stop-fixture';fixture.mkdir(exist_ok=True)
(fixture/'stop.request').unlink(missing_ok=True)
(fixture/'namespace.log').write_text('fixture only; no Simulator or Controller\n')
(fixture/'FIXTURE_ONLY.json').write_text(json.dumps(dict(physical=False,reason='Exercise Action namespace.log marker discovery only')))
completed=CANDIDATE/'evidence/L22/debug/p02-completed-fixture';completed.mkdir(exist_ok=True)
(completed/'namespace.log').write_text('fixture only\n');(completed/'outer.exit').write_text('0\n')
worker=CANDIDATE/'mailboxes/stale-worker-fixture';worker.mkdir(exist_ok=True);(worker/'ready').write_text('{}\n')
(worker/'done').unlink(missing_ok=True)
record=CANDIDATE/'evidence/L15/stale-worker-fixture';record.mkdir(exist_ok=True);(record/'cleanup.json').write_text('{"status":"PASS"}\n')
tree=ast.parse((CANDIDATE/'scripts/native_entry.py').read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['same_process','mailbox']]
scope=dict(ROOT=CANDIDATE,Path=Path,json=json,os=os)
exec(compile(ast.Module(body=functions,type_ignores=[]),'native_entry_exact_functions','exec'),scope)
try:selected=str(scope['mailbox']());stale_rejected=False
except AssertionError:selected=None;stale_rejected=True
run('entry_stop_'+mode,['bash',CANDIDATE/'RECREATE_SIM.sh','stop'])
report=dict(mode=mode,fixture_only=True,action_p02_stop_marker_created=(fixture/'stop.request').exists(),completed_trial_untouched=not (completed/'stop.request').exists(),stale_mailbox_rejected=stale_rejected,selected_mailbox=selected,Simulator_started=False)
(d/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if mode.startswith('patched'):assert all(report[k] for k in ['action_p02_stop_marker_created','completed_trial_untouched','stale_mailbox_rejected'])
