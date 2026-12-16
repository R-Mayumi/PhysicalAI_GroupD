import hashlib,json,shutil,subprocess
from pathlib import Path
from ops import ROOT,STANDARD,PRIOR,BASE,COGNITIVE,PERCEPTION,ACTION,run
bundle=ROOT/'portable';bundle.mkdir()
for name in ['assets','native_downloads','locks','third_part_build_scripts','third_part_patches','third_part_downloads','third_part_dependency_sources','public_references','native_sources']:(bundle/name).mkdir()
receipt=ROOT/'received/Recreate_SIM_20261213'
for file in receipt.glob('*.zip'):shutil.copy2(file,bundle/'assets'/file.name)
shutil.copy2(Path.home()/'Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip',bundle/'assets/DTEAM_GO2_STANDARD_Rev1.1.zip')
for file in (ROOT/'downloads').iterdir():
    if file.suffix=='.deb' or file.name=='llama-59b7165.tar.gz':shutil.copy2(file,bundle/'native_downloads'/file.name)
for source,name in [(COGNITIVE,'DTEAM_GO2_COGNITIVE'),(PERCEPTION,'DTEAM_GO2_PERCEPTION'),(ACTION,'DTEAM_GO2_ACTION')]:
    shutil.copytree(source,bundle/'native_sources'/name,ignore=shutil.ignore_patterns('build','mujoco','__pycache__'),symlinks=True)
shutil.copytree(ROOT/'scripts',bundle/'current_scripts',ignore=shutil.ignore_patterns('__pycache__'))
shutil.copytree(ROOT/'patches',bundle/'current_patches')
shutil.copy2(ROOT/'scripts/bootstrap_portable.py',bundle/'bootstrap_native.py')
shutil.copy2(ROOT/'RECREATE_SIM.sh',bundle/'RECREATE_SIM.sh')
shutil.copytree(PRIOR/'scripts',bundle/'third_part_build_scripts',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','viewer_probe'))
shutil.copytree(PRIOR/'patches',bundle/'third_part_patches',dirs_exist_ok=True)
shutil.copy2(PRIOR/'REBUILD_AND_OPERATE.md',bundle/'THIRD_PART_REBUILD_REFERENCE.md')
for file in (PRIOR/'downloads').iterdir():
    if file.suffix in ['.deb','.whl','.json'] or file.name.endswith('.tar.gz'):shutil.copy2(file,bundle/'third_part_downloads'/file.name)
sources=[]
for source in (PRIOR/'dependency_sources').iterdir():
    if not source.is_dir():continue
    item=dict(name=source.name)
    if (source/'.git').exists():
        item['commit']=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        assert subprocess.call(['git','-C',str(source),'diff','--quiet'])==0
    shutil.copytree(source,bundle/'third_part_dependency_sources'/source.name,ignore=shutil.ignore_patterns('.git','build','install','log','__pycache__'))
    sources.append(item)
(bundle/'third_part_dependency_sources.json').write_text(json.dumps(sources,indent=2))
for package in ['part04','part05','part06']:
    shutil.copytree(ROOT.parent/'20261210T183850+0900/references'/package,bundle/'public_references'/package)
lock=json.loads((PRIOR/'evidence/read_only_underlay_conda.lock.json').read_text())
assert len(lock)==629
(bundle/'locks/ros_ai_conda.lock.json').write_text(json.dumps(lock,indent=2))
(bundle/'locks/ros_ai_explicit.txt').write_text('@EXPLICIT\n'+''.join(x['url']+'\n' for x in lock))
shutil.copy2(STANDARD/'docs/requirements.lock.txt',bundle/'locks/go2_sim.requirements.lock.txt')
shutil.copy2(STANDARD/'verification/ros_contract/requirements.lock.txt',bundle/'locks/go2_contract.requirements.lock.txt')
for name,python in [('go2_sim',STANDARD/'envs/go2_sim/bin/python'),('go2_contract',STANDARD/'envs/go2_contract/bin/python')]:
    run('L23',name+'_actual_freeze',[python,'-B','-m','pip','freeze','--all'])
    shutil.copy2(ROOT/'evidence/L23/preflight'/(name+'_actual_freeze.stdout.txt'),bundle/'locks'/(name+'.actual_freeze.txt'))
shutil.copy2(PRIOR/'evidence/dependency_inventory.json',bundle/'locks/third_part_dependency_inventory.json')
shutil.copy2(ROOT/'evidence/L15/preflight/vulkan_dependency_ledger.json',bundle/'locks/vulkan_dependency_ledger.json')
shutil.copy2(ROOT/'evidence/L15/preflight/model_verification.json',bundle/'MODEL_FETCH_RECIPE.json')
(bundle/'relocation_reference.json').write_text(json.dumps(dict(old_root=str(ROOT),old_standard=str(STANDARD),old_prior=str(PRIOR),old_base=str(BASE)),indent=2))
(bundle/'README.md').write_text('''# N01再構築用の可搬資産

受領ZIP、採用source、native差分、第三部の構築script/依存source/取得台帳、Conda629 package lock、Python lockを含む。venv、build/install、Windows DLL、GGUF本体、今回のPASS statusは含めない。GGUFはMODEL_FETCH_RECIPE.jsonの固定URL/rev/bytes/SHAで別取得する。N01での実ビルド・検収は未実施。

1. MANIFEST.sha256を照合する。第三部原本ZIPを既知SHAで照合し、THIRD_PART_REBUILD_REFERENCE.mdとthird_part_build_scripts/、third_part_patches/、third_part_dependency_sources/、third_part_downloads/で新規第三部を構築する。旧文書の絶対X問題は新L13で開始基準ΔXに解決済み。旧文書にある629 package Condaはlocks/ros_ai_conda.lock.jsonが正本。新PCではros_ai_explicit.txtを使い新しいprefixを作成し、lockのSHAを照合する。管理者操作や既存prefix更新は行わない。
2. 第三部sources/archivesの固定SDK sourceを展開し、新Conda Python3.10でenvs/go2_simとgo2_contractを新規作成。locksのrequirementsを各venvへ導入し、SDK1.0.1は公式814556d… sourceを別途導入する。既存B venvをコピーしない。freezeの旧editable pathは取得元の参照で、新PCの配置先ではない。
3. 新規第四〜六部候補を準備する（この処理はSimulator/LLMを起動しない）:

```bash
python3 bootstrap_native.py --bundle "$PWD" --destination /path/to/new-candidate --third-root /path/to/third-session/workspaces/DTEAM_GO2_STANDARD --ros-prefix /path/to/new-ros-ai
```

4. 新候補scripts/l15_build.py→l15_build_metadata.py、l16_build.pyを順に実行しnative buildを行う。GGUFを固定SHAで照合してdownloadsへ置き、入力照合結果をL15/preflightへ記録する（--modelで既存正規資産を渡す方法もある）。同じ通常利用者の描画sessionとuser/PID/net namespaceが利用可能なことを実測する。
5. 新候補のRECREATE_SIM.shのみを通常入口とし、現地で共通契約・隔離→LLM→非運動認知→静止知覚→P01→P02を独立検収する。旧PASSを新PCのPASSにしない。第四部固定閉ループの失敗0.499826mと第五部D打切りを保全し、閾値/Prompt/API/モデルを変更して合格にしない。第六部P04はRoyの別途明示承認なしには実行しない。

新規配置・原本照合・パス再構成は同PCの別rootで確認する。N01でのABI/GPU/性能/正式検収や第七部/実機の成立を保証するものではない。
''')
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(8*1024*1024):h.update(data)
    return h.hexdigest()
files=sorted(p for p in bundle.rglob('*') if p.is_file() and not p.is_symlink())
(bundle/'MANIFEST.sha256').write_text(''.join(digest(p)+'  '+str(p.relative_to(bundle))+'\n' for p in files))
print(json.dumps(dict(portable_files=len(files),bytes=sum(p.stat().st_size for p in files)),indent=2))
