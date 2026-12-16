import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
from ops import ROOT, STANDARD, OLD, UNDERLAY, run, status, clean_env

for label,args in [
    ('l01_os',['cat','/etc/os-release']),('l01_kernel',['uname','-a']),
    ('l01_cpu',['lscpu']),('l01_memory',['free','-b']),('l01_disk',['df','-B1',str(ROOT)]),
    ('l01_filesystem',['findmnt','-T',str(ROOT),'-o','TARGET,SOURCE,FSTYPE,OPTIONS']),
    ('l01_compiler',['g++','--version']),('l01_cmake',[UNDERLAY/'bin/cmake','--version']),
    ('l01_host_sockets_before',['ss','-H','-lntu']),
    ('l01_host_timesync_before',['timedatectl','show','--property=NTP','--property=NTPSynchronized']),
    ('l01_release_manifest',['sha256sum','--strict','-c','RELEASE_MANIFEST.sha256']),
    ('l01_fixed_assets',['sha256sum','--strict','-c','sources/FIXED_ASSETS.sha256']),
    ('l01_runtime_entries',['sha256sum','--strict','-c','sources/RUNTIME_ENTRIES.sha256'])]:
    run(label,args,required=False)

materialized=[]
specs=[('groupd-r7.bundle','PhysicalAI_GroupD','c77e5e04d171948858ed5912216bacb43537a41e'),
       ('unitree_ros2.bundle','upstream/unitree_ros2','668d1ec5a05d1c38d3306bdca7d59f2ba3581a88'),
       ('unitree_mujoco.bundle','upstream/unitree_mujoco','1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d'),
       ('unitree_sdk2.bundle','upstream/unitree_sdk2','b7fec6020eb93d4c059a6edf19905e12a75a8d3d'),
       ('guide-controller-r9.bundle','upstream/r9_mujoco_controller_candidate','2fb5ca67b2b5e7325baca03cb55553c11218dcf8')]
for i,(bundle,destination,commit) in enumerate(specs):
    dest=STANDARD/destination
    run(f'l01_clone_{i}',['git','clone','--no-checkout',STANDARD/'sources/git'/bundle,dest])
    run(f'l01_checkout_{i}',['git','-C',dest,'checkout','--detach',commit])
    _,head,_=run(f'l01_head_{i}',['git','-C',dest,'rev-parse','HEAD'])
    assert head.strip()==commit
    materialized.append({'bundle':bundle,'destination':str(dest),'commit':commit})

for source,dest,strip in [('unitree-sdk2-python-official-814556d.tar.gz',STANDARD/'upstream/unitree_sdk2_python',1),
                          ('mujoco-3.3.6-linux-x86_64.tar.gz',STANDARD/'r9_mujoco_cpp',0)]:
    dest.mkdir(parents=True,exist_ok=True)
    with tarfile.open(STANDARD/'sources/archives'/source) as t:
        for m in t.getmembers():
            parts=Path(m.name).parts
            assert not Path(m.name).is_absolute() and '..' not in parts
            assert not m.islnk()
            if strip:
                m.name=str(Path(*parts[strip:])) if len(parts)>strip else '.'
            if m.issym():
                assert not Path(m.linkname).is_absolute() and '..' not in Path(m.linkname).parts
            t.extract(m,dest,filter='data')
for item in (STANDARD/'sources/r9_mujoco_cpp').iterdir():
    if item.is_dir():shutil.copytree(item,STANDARD/'r9_mujoco_cpp'/item.name)
    else:shutil.copy2(item,STANDARD/'r9_mujoco_cpp'/item.name)
run('l01_approved_path_patch',['git','-C',STANDARD/'PhysicalAI_GroupD','apply',STANDARD/'evidence/S04/path_patch.diff'])
(ROOT/'evidence/materialized_sources.json').write_text(json.dumps(materialized,indent=2)+'\n')
facts={'display':{k:os.environ.get(k) for k in ['DISPLAY','WAYLAND_DISPLAY','XDG_SESSION_TYPE']},
       'container_executables':{k:shutil.which(k) for k in ['docker','podman']},
       'container_sockets':{k:Path(k).exists() for k in ['/var/run/docker.sock',f'/run/user/{os.getuid()}/podman/podman.sock']},
       'path':str(ROOT),'underlay':str(UNDERLAY),'cmake':str(UNDERLAY/'bin/cmake'),
       'chosen_route':'native Ubuntu24.04, read-only Conda Humble underlay plus independent source/dependency prefixes',
       'alternative':'independent Ubuntu22.04 rootfs/container; no existing Docker/Podman executable/socket. Revisit if native ABI cannot be resolved.',
       'estimate':'source/dependency build budget <=15 GiB disk, 2 concurrent compile jobs to bound RAM; observed free resources in l01_memory/l01_disk',
       'rmw_policy':'Fast DDS for contract; Cyclone DDS for R7 official communication; separate sessions'}
(ROOT/'evidence/l01_route.json').write_text(json.dumps(facts,indent=2)+'\n')
status('L01','進行中','固定資産の照合・新規配置完了。隔離・描画診断後に経路確定。')
print('Source materialization complete.',flush=True)
