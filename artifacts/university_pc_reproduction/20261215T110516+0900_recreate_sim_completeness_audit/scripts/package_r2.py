"""Make a corrected portable input set; preserve original sealed input archive."""
import ast,difflib,hashlib,json,shutil
from audit_ops import *
bundle=ROOT/('portable_'+__import__('sys').argv[1] if len(__import__('sys').argv)>1 else 'portable_r2');shutil.copytree(BASELINE/'portable',bundle)
paths=['scripts/native_entry.py','scripts/llm_host.py','scripts/capture_local_fingerprints.py',
 'workspaces/DTEAM_GO2_ACTION/evidence/A03_R04/implementation/client.py',
 'workspaces/DTEAM_GO2_ACTION/evidence/A03_R04/implementation/p01.sh']
records=[]
for rel in paths:
    after=(CANDIDATE/rel).read_text()
    normalized_after=after.replace(str(CANDIDATE),str(BASELINE))
    existing=BASELINE/rel
    before=existing.read_text() if existing.exists() else ''
    patch=ROOT/'patches'/('cumulative__'+rel.replace('/','__')+'.patch')
    patch.write_text(''.join(difflib.unified_diff(before.splitlines(True),normalized_after.splitlines(True),fromfile='a/'+rel if before else '/dev/null',tofile='b/'+rel)))
    destination=bundle/'r2_updates'/rel;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(normalized_after)
    records.append(dict(path=rel,before_sha256=hashlib.sha256(before.encode()).hexdigest() if before else None,normalized_after_sha256=hashlib.sha256(normalized_after.encode()).hexdigest(),live_after_sha256=sha(CANDIDATE/rel),patch=str(patch.relative_to(ROOT))))
# An early source check is useful before a native executable manifest exists.
entry=bundle/'r2_updates/scripts/native_entry.py';before=entry.read_text()
old="if a.command=='verify-assets':raise SystemExit(execute(['sha256sum','--strict','-c',ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256']))"
new="""if a.command=='verify-assets':
    manifest=ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256'
    if not manifest.exists():
        manifest=ROOT/'SOURCE_INPUT_MANIFEST.sha256'
        print('Source input integrity only; native runtime has not been sealed.',flush=True)
    raise SystemExit(execute(['sha256sum','--strict','-c',manifest]))"""
assert old in before or new in before;entry.write_text(before.replace(old,new))
# Apply the exact same reviewed fallback to the current candidate.
live=CANDIDATE/'scripts/native_entry.py';value=live.read_text();assert old in value or new in value;live.write_text(value.replace(old,new))
records[0]['live_after_sha256']=sha(live);records[0]['normalized_after_sha256']=sha(entry)
(ROOT/'patches/cumulative__scripts__native_entry.py.patch').write_text(''.join(difflib.unified_diff((BASELINE/'scripts/native_entry.py').read_text().splitlines(True),entry.read_text().splitlines(True),fromfile='a/scripts/native_entry.py',tofile='b/scripts/native_entry.py')))
for bootstrap in [bundle/'bootstrap_native.py',bundle/'current_scripts/bootstrap_portable.py']:
    text=bootstrap.read_text();needle="prefix=dest/'prefix/vulkan';prefix.mkdir()"
    addition='''# R2 changes are applied after the original idempotent path-port driver.
updates=b/'r2_updates'
if updates.exists():
    for source in updates.rglob('*'):
        if not source.is_file():continue
        rel=source.relative_to(updates);target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
        text=source.read_text()
        for old,new in replacements:text=text.replace(old,new)
        target.write_text(text)
# This manifest covers source inputs, not native build or functional acceptance.
inputs=[p for p in (dest/'originals').rglob('*') if p.is_file()]
inputs += [p for p in (dest/'scripts').rglob('*') if p.is_file()]
inputs += [dest/'RECREATE_SIM.sh']
(dest/'SOURCE_INPUT_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\\n' for p in sorted(inputs)))
'''
    assert needle in text;bootstrap.write_text(text.replace(needle,addition+needle))
(bundle/'R2_CHANGESET.json').write_text(json.dumps(dict(base_sealed_root=str(BASELINE),changes=records,scope='Lifecycle, raw-error logging, total HTTP deadline and prospective P02 metadata only. Fixed model/prompt/schema/control/criteria unchanged.',not_inherited='No local P01/P02 PASS files copied'),indent=2))
readme=bundle/'README.md';old_readme=readme.read_text()
readme.write_text('''# Native可搬入力 R2（追加監査後）

R1の通常STOP検出、終了済みready拒否、HTTP異常本文保全、HTTP総期限を修正。P01実行中STOPと実LLM推論中STOP、実HTTP80秒timeout/遅い分割応答を追加確認した。固定モデル/Prompt/Schema/制御/閾値は変更していない。

R2は配置driverの後でr2_updates/を適用する。元ZIPと原本manifestは変更しない。展開直後のRECREATE_SIM.sh verify-assetsはSOURCE_INPUT_MANIFEST.sha256の入力整合だけを検査し、Native実行や検収PASSを意味しない。現地build・検収の結果は各PCで新規生成する。

P02入口では今後の実行前後に64個の現地指紋とNTP/clocksourceを記録する。前回P02の欠けた事前記録を作り直したものではない。今回の補助処理確認はmetadata-onlyで、P02の再運動は行っていない。

同PCの新規rootでllama-server/観測器のソース再buildとP01/LLMの通常入口を確認。N01本体のABI/GPU/性能と正式P04は未検証。Royの別途承認なしにP04を実行しない。第四部の距離不足、第五部Dの未完了、ENV09 BLOCKEDとN02の既知判定を保全する。

以下は元の再構築手順（R2の修正を上記のとおり追加適用）。

'''+old_readme)
files=sorted(p for p in bundle.rglob('*') if p.is_file() and p!=bundle/'MANIFEST.sha256')
(bundle/'MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(bundle))+'\n' for p in files))
(ROOT/'evidence/r2_packaging.json').write_text(json.dumps(dict(portable_files=len(files),changes=records,bundle=str(bundle)),indent=2))
print(json.dumps(dict(files=len(files),bundle=str(bundle))))
