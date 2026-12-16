from ops import ROOT,STANDARD
entry=ROOT/'workspaces/COGNITIVE_STANDARD/env/dds.sh'
assert entry.is_symlink();entry.unlink()
entry.write_text('#!/usr/bin/env bash\n# Keep the sealed ROS and DDS entries in the same real workspace.\nsource "'+str(STANDARD/'env/dds.sh')+'" "$@"\n')
