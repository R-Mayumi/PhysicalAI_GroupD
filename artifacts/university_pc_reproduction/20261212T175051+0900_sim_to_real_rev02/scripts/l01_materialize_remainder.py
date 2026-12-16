"""Retry extraction after inspecting archive: official SDK tar has no root wrapper."""
import json
import os
from pathlib import Path
import shutil
import tarfile
from ops import ROOT, STANDARD, UNDERLAY, run, status

for source,dest in [('unitree-sdk2-python-official-814556d.tar.gz',STANDARD/'upstream/unitree_sdk2_python'),
                    ('mujoco-3.3.6-linux-x86_64.tar.gz',STANDARD/'r9_mujoco_cpp')]:
    dest.mkdir(parents=True,exist_ok=True)
    with tarfile.open(STANDARD/'sources/archives'/source) as t:
        for m in t.getmembers():
            assert not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
            assert not m.islnk()
            if m.issym(): assert not Path(m.linkname).is_absolute() and '..' not in Path(m.linkname).parts
        t.extractall(dest,filter='data')
for item in (STANDARD/'sources/r9_mujoco_cpp').iterdir():
    if item.is_dir():shutil.copytree(item,STANDARD/'r9_mujoco_cpp'/item.name)
    else:shutil.copy2(item,STANDARD/'r9_mujoco_cpp'/item.name)
(STANDARD/'r9_mujoco_cpp/simulate_r9/mujoco').symlink_to('../mujoco-3.3.6')
(STANDARD/'r9_mujoco_cpp/unitree_robots').symlink_to('../upstream/unitree_mujoco/unitree_robots')
run('l01_approved_path_patch',['git','-C',STANDARD/'PhysicalAI_GroupD','apply',STANDARD/'evidence/S04/path_patch.diff'])
run('l01_runtime_entries_after_materialize',['sha256sum','--strict','-c','sources/RUNTIME_ENTRIES.sha256'])
facts={'display':{k:os.environ.get(k) for k in ['DISPLAY','WAYLAND_DISPLAY','XDG_SESSION_TYPE']},
       'container_executables':{k:shutil.which(k) for k in ['docker','podman']},
       'container_sockets':{k:Path(k).exists() for k in ['/var/run/docker.sock',f'/run/user/{os.getuid()}/podman/podman.sock']},
       'path':str(ROOT),'underlay':str(UNDERLAY),'cmake':str(UNDERLAY/'bin/cmake'),
       'chosen_route':'native Ubuntu24.04, read-only Conda Humble underlay plus independent source/dependency prefixes',
       'alternative':'independent Ubuntu22.04 rootfs/container; no existing Docker/Podman executable/socket. Revisit if native ABI cannot be resolved.',
       'estimate':'source/dependency build <=15 GiB disk initially, 2 concurrent compiler jobs; see measured l01_memory/l01_disk',
       'rmw_policy':'Fast DDS for contract; Cyclone DDS for R7 official communication; separate sessions',
       'initial_materialization_failure':'tar wrapper assumption corrected after tar member inspection; no upstream source modification'}
(ROOT/'evidence/l01_route.json').write_text(json.dumps(facts,indent=2)+'\n')
status('L01','進行中','固定資産照合・新規配置完了。native独立prefixを採用。隔離・描画診断を実施する。')
