"""Port only environment/interpreter paths; preserve original entry snapshots and diffs."""
import difflib
from pathlib import Path
import shutil
from ops import ROOT, STANDARD, OLD
venvs=STANDARD/'envs';venvs.mkdir(exist_ok=True)
for name in ['go2_sim','go2_contract']:
    (venvs/name).symlink_to(OLD/'workspaces/DTEAM_GO2_STANDARD/envs'/name,target_is_directory=True)
(STANDARD/'upstream/unitree_ros2/cyclonedds_ws/install').symlink_to(ROOT/'prefix/messages',target_is_directory=True)
native='''#!/usr/bin/env bash
# Native Ubuntu24.04 port: read-only Conda Humble plus independent local overlays.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then printf 'Source this file.\\n' >&2; exit 2; fi
_go2_native_ros() {
  local root session base=/home/scg-hp2/miniforge3/envs/ros_ai
  root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P) || return
  session=$(cd -- "$root/../.." && pwd -P) || return
  [[ -x $base/bin/python && -r $session/prefix/messages/setup.bash ]] || return 1
  export PATH="$session/prefix/controls/bin:$session/prefix/control_deps/bin:$base/bin:/usr/sbin:/usr/bin:/sbin:/bin"
  export AMENT_PREFIX_PATH="$session/prefix/controls:$session/prefix/control_deps:$session/prefix/messages:$session/prefix/rosidl:$base"
  export CMAKE_PREFIX_PATH="$AMENT_PREFIX_PATH"
  export PYTHONPATH="$session/prefix/python_deps:$session/prefix/controls/lib/python3.10/site-packages:$session/prefix/control_deps/lib/python3.10/site-packages:$session/prefix/messages/lib/python3.10/site-packages:$session/prefix/rosidl/lib/python3.10/site-packages"
  export LD_LIBRARY_PATH="$session/prefix/controls/lib:$session/prefix/control_deps/lib:$session/prefix/messages/lib:$session/prefix/native_dev/usr/lib/x86_64-linux-gnu:$session/prefix/glfw/usr/lib/x86_64-linux-gnu:$base/lib"
  export ROS_DISTRO=humble ROS_VERSION=2 ROS_PYTHON_VERSION=3
  export DTEAM_GO2_WORKSPACE="$root" DTEAM_GO2_ENV_KIND=ros
}
if _go2_native_ros; then unset -f _go2_native_ros; else unset -f _go2_native_ros; return 1; fi
'''
for relative,replacement in [('env/ros.sh',native),('PhysicalAI_GroupD/simulation/GO2_VERIFY.sh',None)]:
    path=STANDARD/relative;before=path.read_text()
    original=ROOT/'evidence/original_runtime_entries'/relative;original.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(path,original)
    if replacement is None:
        assert 'timeout 27s /usr/bin/python3 -u' in before
        replacement=before.replace('timeout 27s /usr/bin/python3 -u','timeout 27s python3 -u')
    path.write_text(replacement)
    (ROOT/'patches'/('native_'+path.name+'.patch')).write_text(''.join(difflib.unified_diff(
        before.splitlines(True),replacement.splitlines(True),fromfile='original/'+relative,tofile='native/'+relative)))
print('Native environment and interpreter entries prepared; fixed skills and schemas unchanged.')
