import difflib,hashlib,json
from ops import ROOT,COGNITIVE
p=COGNITIVE/'l06/stage/tools/sim_session.sh';before=p.read_text();after=before.replace('root=$1 out=$2 mode=$3 outer=$4','source "'+str(ROOT/'scripts/native_env.sh')+'"\nroot=$1 out=$2 mode=$3 outer=$4')
assert before!=after;p.write_text(after)
(ROOT/'patches/cognitive_supervisor_native_environment.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/l06/stage/tools/sim_session.sh',tofile='b/l06/stage/tools/sim_session.sh')))
# Gate replay path resolution only. Production admission and frozen numerical rules are untouched.
p=COGNITIVE/'l07/gate_replay.py';before=p.read_text();after=before.replace('standard = Path.home() / "DTEAM_GO2_STANDARD"','standard = Path(os.environ["DTEAM_GO2_WORKSPACE"])');assert before!=after;p.write_text(after)
(ROOT/'patches/cognitive_gate_replay_native_path.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/l07/gate_replay.py',tofile='b/l07/gate_replay.py')))
files=sorted([p for folder in [COGNITIVE/'l06',COGNITIVE/'l02'] for p in folder.rglob('*') if p.is_file() and '/build/' not in str(p) and '/mujoco/' not in str(p)])
(ROOT/'evidence/L17/NATIVE_COGNITIVE_FREEZE.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT))+'\n' for p in files))
