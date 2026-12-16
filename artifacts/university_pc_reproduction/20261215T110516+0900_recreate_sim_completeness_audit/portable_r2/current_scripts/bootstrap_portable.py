"""Prepare a fresh native candidate from portable inputs; never copy measured PASS statuses."""
import argparse,hashlib,json,os,shutil,stat,subprocess,tarfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--third-root',type=Path,required=True);p.add_argument('--ros-prefix',type=Path,required=True);p.add_argument('--model',type=Path);a=p.parse_args()
b=a.bundle.resolve();dest=a.destination.resolve();third=a.third_root.resolve();base=a.ros_prefix.resolve()
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(8*1024*1024):h.update(data)
    return h.hexdigest()
for line in (b/'MANIFEST.sha256').read_text().splitlines():
    wanted,name=line.split('  ',1);assert sha(b/name)==wanted,name
assert not dest.exists() and (base/'bin/python').is_file()
for rel,wanted in [('contracts/Go2_共通インターフェース.schema.json','cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe'),('tools/r1_drive.py','6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1')]:assert sha(third/rel)==wanted,rel
assert (third/'r9_mujoco_cpp/mujoco-3.3.6/lib/libmujoco.so.3.3.6').exists(),'Rebuild the third part first; see THIRD_PART_REBUILD_REFERENCE.md.'
for name in ['originals','workspaces','downloads','scripts','evidence','reports','prefix','patches','mailboxes','instructions']:(dest/name).mkdir(parents=True)
mapping=json.loads((b/'relocation_reference.json').read_text())
replacements=[(mapping['old_root'],str(dest)),(mapping['old_standard'],str(third)),(mapping['old_base'],str(base)),(mapping['old_prior'],str(third.parents[1]))]
def copy_text_tree(source,target):
    shutil.copytree(source,target,dirs_exist_ok=True)
    for f in target.rglob('*'):
        if f.is_file():
            try:text=f.read_text(encoding='utf-8')
            except UnicodeError:continue
            for old,new in replacements:text=text.replace(old,new)
            f.write_text(text,encoding='utf-8')
for package in ['COGNITIVE','PERCEPTION','ACTION']:
    with zipfile.ZipFile(b/'assets'/('DTEAM_GO2_'+package+'_RELEASE.zip')) as z:
        for info in z.infolist():
            path=Path(info.filename);mode=info.external_attr>>16
            assert not path.is_absolute() and '..' not in path.parts and not stat.S_ISLNK(mode)
        z.extractall(dest/'originals')
    package_root=dest/'originals'/('DTEAM_GO2_'+package)
    for line in (package_root/'RELEASE_MANIFEST.sha256').read_text().splitlines():
        wanted,rel=line.split('  ',1);assert sha(package_root/rel)==wanted
    copy_text_tree(b/'native_sources'/('DTEAM_GO2_'+package),dest/'workspaces'/('DTEAM_GO2_'+package))
copy_text_tree(b/'current_scripts',dest/'scripts')
copy_text_tree(b/'current_patches',dest/'patches')
shutil.copy2(b/'RECREATE_SIM.sh',dest/'RECREATE_SIM.sh')
(dest/'session.json').write_text(json.dumps(dict(existing_third_part=str(third),created_by='portable bootstrap; no local measurement yet',ros_prefix=str(base)),indent=2))
for name in ['L13','L14','L15','L16','L17','L18','L19','L20','L21','L22','L23']:(dest/'evidence'/name).mkdir()
(dest/'loop_results.json').write_text('{}\n')
(dest/'LOOP_STATUS.md').write_text('# 新規Native候補\n\n原本照合・配置のみ。L13〜L23は現地未検証。旧PASSは複写していない。\n')
(dest/'reports/P04_READINESS.json').write_text(json.dumps(dict(status='BLOCKED',reason='Roy承認なし。新PCのP01/P02も未検証。',formal_motion_run=False),ensure_ascii=False,indent=2))
# Produce path wrappers without executing the historical progress checkpoint in its setup driver.
prepare=(dest/'scripts/prepare_native.py').read_text();prepare='\n'.join(line for line in prepare.splitlines() if not line.startswith("checkpoint('L14'"))+'\n'
(dest/'scripts/prepare_native.py').write_text(prepare)
for driver in ['prepare_native.py','l17_env_resolve.py','l17_dds_resolve.py']:
    subprocess.run(['/usr/bin/python3','-B',str(dest/'scripts'/driver)],check=True)
# R2 changes are applied after the original idempotent path-port driver.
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
(dest/'SOURCE_INPUT_MANIFEST.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(dest))+'\n' for p in sorted(inputs)))
prefix=dest/'prefix/vulkan';prefix.mkdir()
for file in (b/'native_downloads').iterdir():
    shutil.copy2(file,dest/'downloads'/file.name)
    if file.suffix=='.deb':subprocess.run(['dpkg-deb','-x',str(file),str(prefix)],check=True)
(prefix/'usr/lib/x86_64-linux-gnu/libvulkan.so.1').symlink_to('/lib/x86_64-linux-gnu/libvulkan.so.1')
archive=dest/'downloads/llama-59b7165.tar.gz'
with tarfile.open(archive) as t:
    assert t.pax_headers.get('comment')=='59b716523f1ba73be12a9f0f51eb4c072b7fa523'
    t.extractall(dest/'workspaces',filter='data')
if a.model:
    assert a.model.stat().st_size==2707513696 and sha(a.model)=='25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c'
    (dest/'downloads/Qwen3.5-4B-Q4_K_M.gguf').symlink_to(a.model.resolve())
    (dest/'evidence/L15/preflight').mkdir()
    (dest/'evidence/L15/preflight/model_verification.json').write_text(json.dumps(dict(status='PASS',meaning='input hash only; inference untested',sha256=sha(a.model),path=str(a.model.resolve()))))
print(json.dumps(dict(status='LAYOUT_PREPARED',destination=str(dest),measured_loop_passes=0,next='Build L15/L16 in this fresh root, then perform independent local non-motion acceptance. P04 remains blocked.'),ensure_ascii=False))
