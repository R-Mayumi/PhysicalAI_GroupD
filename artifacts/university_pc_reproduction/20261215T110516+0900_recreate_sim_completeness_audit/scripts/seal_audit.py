import json,subprocess
from audit_ops import *
assert json.loads((ROOT/'evidence/final_host_cleanup.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/r2_input_validation.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/http_transport_patched-deadline/result.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/ordinary_entry_llm_deadline/result.json').read_text())['status']=='PASS'
assert json.loads((ROOT/'evidence/ordinary_entry_p01_stop/result.json').read_text())['status']=='PASS_STOP_TEST'
summary=dict(audit_finished_jst=now(),requirements_mapped=40,baseline_preserved=True,
 defects_fixed=['Action namespace.log STOP omission','stale ready accepted after worker exit','abnormal HTTP raw body discarded','socket timeout did not impose a total deadline'],
 additions=['P01 normal entry and cancellation','LLM normal entry and in-flight STOP','real HTTP80s plus drip response fixture','same-window P02 RTPS and terminal gap','fresh-root native builds','R2 portable bootstrap and source verification'],
 residual_recording_gaps=['original P02 immediate pre-run NTP snapshot missing','separate historical fingerprints.pre missing; existing earlier freeze is available','P02 monitor-window CPU time series not collected'],
 prospective_fix='R2 P02 entry captures 64 critical file fingerprints and clock configuration pre/after; verified metadata-only',
 intentional_omissions=['L18 later motion trials stopped after first failure','P04 formal lacks Roy approval','R2 full cognitive/perception/P02 physical reacceptance not run','N01 actual hardware not available'],
 additional_Simulator_runs=0,additional_Controller_runs=0,additional_skill_dispatches=0,real_robot_connections=0,
 baseline_physical_results='L18 FAIL / L20 D unfinished / P02 static measurements PASS with recording limitations',
 overall='Audit and R2 lifecycle/logging repair complete; full formal/physical acceptance is not claimed')
(ROOT/'reports/AUDIT_RESULT.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(ROOT/'README.md').write_text('''# Recreate SIM 調査漏れの追加監査

40施工項目を照合し、通常STOP、終了済みready、HTTP異常本文、HTTP総期限の4不備を再現・補修。封印済みR1原本/runtime/evidenceは保全。追加Simulator/Controller/技能起動0、Go2接続0。

詳細はreports/REQUIREMENT_COVERAGE.mdとAUDIT_RESULT.json。workspaceのdocs/university_pc_reproduction/RECREATE_SIM_20261215_AUDIT.mdが日本語総合報告。

補修後の通常入口はcandidate/RECREATE_SIM.sh。旧L18 FAIL、旧L20 D未完了、G04既知FAIL、ENV09 BLOCKED、正式P04承認待ちは変えない。R2で認知/知覚全工程とP02本体の再運動はしていない。

P02終端gap/同じ窓のwireは既存ログから追加集計済み。一方、前回開始前の独立fingerprints.preとNTP状態のsnapshotは不足。今回の読取り結果を当時の事前採取と呼ばない。今後のP02は64指紋と時計状態を前後採取する。CPUはmonitor窓前の平均値のみ。

可搬資産の最終版はportable_r2_final/とN01_RECREATE_NATIVE_INPUTS_R2.tar.gz（sha256ファイルを照合）。N01本体の実検収は未実施。R2の再展開は過去の測定PASSをコピーしない。

patches/cumulative__*.patchが全差分。evidence/は未補修の不備再現、補修後fixture、実P01/実LLMの通常入口/STOP、build、元成果物manifest保全、回収を保存する。fixtureと実LLM、未実施とFAILを区別する。
''')
files=[];links=[]
for folder in ['scripts','patches','originals','instructions','prefix','workspaces','downloads']:
    for p in (CANDIDATE/folder).rglob('*'):
        if '__pycache__' in p.parts:continue
        if p.is_symlink():links.append(dict(path=str(p.relative_to(CANDIDATE)),target=str(p.readlink()),exists=p.exists(),required='share/doc' not in str(p)))
        if p.is_file():files.append(p)
for name in ['RECREATE_SIM.sh','README.md','session.json']:
    files.append(CANDIDATE/name)
assert all(x['exists'] for x in links if x['required'])
(CANDIDATE/'RUNTIME_LINKS.json').write_text(json.dumps(links,indent=2));files.append(CANDIDATE/'RUNTIME_LINKS.json')
(CANDIDATE/'RUNTIME_CANDIDATE_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(CANDIDATE))+'\n' for p in sorted(set(files))))
run('r2_runtime_manifest',['bash',CANDIDATE/'RECREATE_SIM.sh','verify-assets'],timeout=120)
raw=[]
for folder in [ROOT/'reports',ROOT/'evidence',CANDIDATE/'evidence',ROOT/'scripts',ROOT/'patches']:
    for p in folder.rglob('*'):
        if not p.is_file() or p.is_symlink():continue
        if p==ROOT/'evidence/commands.jsonl' or '/audit_seal_verify/' in str(p):continue
        raw.append(p)
raw += [ROOT/'README.md',ROOT/'session.json']
(ROOT/'AUDIT_EVIDENCE_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(ROOT))+'\n' for p in sorted(set(raw))))
run('audit_seal_verify',['sha256sum','--strict','-c',ROOT/'AUDIT_EVIDENCE_MANIFEST.sha256'],timeout=120)
(ROOT/'SEAL_RESULT.json').write_text(json.dumps(dict(status='PASS',requirements=40,audit_evidence_files=len(set(raw)),runtime_files=len(set(files)),
 runtime_manifest_sha256=sha(CANDIDATE/'RUNTIME_CANDIDATE_MANIFEST.sha256'),audit_manifest_sha256=sha(ROOT/'AUDIT_EVIDENCE_MANIFEST.sha256'),archive=json.loads((ROOT/'evidence/r2_portable_archive.json').read_text()),
 note='mutable commands index and seal verification logs excluded; does not assert full formal acceptance'),indent=2))
print(json.dumps(dict(status='PASS',runtime_files=len(set(files)),audit_evidence_files=len(set(raw)),fixed_defects=4)))
