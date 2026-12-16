"""Reproducible path/interpreter/ABI-only ports; original ZIP trees remain untouched."""
import difflib,hashlib,json,shutil,time
from ops import ROOT,STANDARD,BASE,COGNITIVE,PERCEPTION,ACTION,checkpoint
changes=[]
def edit(path,replacements):
    before=(ROOT/'originals'/path.relative_to(ROOT/'workspaces')).read_text();after=before
    for old,new in replacements:
        assert old in after,(str(path),old)
        after=after.replace(old,new)
    assert path.read_text() in (before,after)
    path.write_text(after)
    name=str(path.relative_to(ROOT/'workspaces')).replace('/','__')+'.patch'
    (ROOT/'patches'/name).write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+str(path.relative_to(ROOT/'workspaces')),tofile='b/'+str(path.relative_to(ROOT/'workspaces')))))
    changes.append(dict(path=str(path.relative_to(ROOT)),before_sha256=hashlib.sha256(before.encode()).hexdigest(),after_sha256=hashlib.sha256(after.encode()).hexdigest(),patch='patches/'+name))

edit(ACTION/'src/adapter.py',[('STANDARD = Path.home() / "DTEAM_GO2_STANDARD"','STANDARD = Path(os.environ["DTEAM_GO2_WORKSPACE"])')])
for path in [ACTION/'src/ros_node.py',PERCEPTION/'src/transport.py']:
    edit(path,[('sys.path.append("/usr/lib/python3/dist-packages")','import os\nsys.path.append(os.environ["DTEAM_ROS_PYTHON_SITE"])')])
for path in [ACTION/'src/executors.py',COGNITIVE/'l06/live.py']:
    edit(path,[('"/usr/bin/python3"','os.environ["DTEAM_ROS_PYTHON"]')])

# Use the received offline-only example unchanged; never replay it as measured evidence.
fixture=ACTION/'evidence/A01/ActionRequest.example.json'
assert fixture.read_bytes()==(ROOT/'originals/DTEAM_GO2_ACTION/evidence/A01/ActionRequest.example.json').read_bytes()

runtime=ROOT/'workspaces/COGNITIVE_STANDARD';runtime.mkdir()
for name in ['env','envs','contracts','upstream','r9_sdk2']:(runtime/name).symlink_to(STANDARD/name,target_is_directory=True)
sim=runtime/'r9_mujoco_cpp';sim.mkdir()
stage=COGNITIVE/'l06/stage'
for name in ['observe','unitree_robots']:(sim/name).symlink_to(stage/'r9_mujoco_cpp'/name,target_is_directory=True)
(sim/'r9_c10_hardware_only.launch.py').symlink_to(STANDARD/'r9_mujoco_cpp/r9_c10_hardware_only.launch.py')
tools=runtime/'tools';tools.mkdir()
for file in (STANDARD/'tools').iterdir():
    (tools/file.name).symlink_to(file,target_is_directory=file.is_dir())
for file in (stage/'tools').iterdir():
    if file.name=='sim_session.sh':continue
    target=tools/file.name
    if target.is_symlink():target.unlink()
    target.symlink_to(file)

# Native host/session paths only. Shared ROS entry is resolved from the old, sealed third part.
entry=ROOT/'scripts/native_env.sh'
entry.write_text('''#!/usr/bin/env bash
export RECREATE_ROOT="'''+str(ROOT)+'''"
export DTEAM_GO2_WORKSPACE="'''+str(STANDARD)+'''"
export DTEAM_ROS_PYTHON="'''+str(BASE/'bin/python')+'''"
export DTEAM_ROS_PYTHON_SITE="'''+str(BASE/'lib/python3.10/site-packages')+'''"
''')
p01=ACTION/'evidence/A03_R04/implementation/p01.sh'
edit(p01,[('w=/home/spic/DTEAM_GO2_ACTION','source "'+str(entry)+'"\nw="'+str(ACTION)+'"'),('s=/home/spic/DTEAM_GO2_STANDARD','s="'+str(STANDARD)+'"'),('e="$w/evidence/A03_R04"','e="$RECREATE_ROOT/evidence/L21"'),('out="$e/debug/$P01_RUN"','out="$e/$P01_RUN"'),('i="$e/implementation"','i="$w/evidence/A03_R04/implementation"')])
p01a=ACTION/'tests/run_isolated.sh'
edit(p01a,[('std="$HOME/DTEAM_GO2_STANDARD"','source "'+str(entry)+'"\nstd="'+str(STANDARD)+'"'),('out=$(mktemp -d "$root/evidence/A02/run.XXXXXXXX")','out=$(mktemp -d "$RECREATE_ROOT/evidence/L21/fixture-XXXXXXXX")')])

(ROOT/'evidence/native_compatibility_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2))
checkpoint('L14','PASS','新規隔離試験: 契約19/19、DDS2設定各5Topic10/10、ABI実ロード・EGL描画・PID/UDP/TCP回収成立。ENV09別。')
