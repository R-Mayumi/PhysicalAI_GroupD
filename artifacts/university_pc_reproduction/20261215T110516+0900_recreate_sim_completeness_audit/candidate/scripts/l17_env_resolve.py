"""Resolve the sealed third-part entry directly, without changing its root calculation."""
from ops import ROOT,STANDARD
runtime=ROOT/'workspaces/COGNITIVE_STANDARD';env=runtime/'env'
assert env.is_symlink();env.unlink();env.mkdir()
for p in (STANDARD/'env').iterdir():
    if p.name=='ros.sh':continue
    (env/p.name).symlink_to(p,target_is_directory=p.is_dir())
(env/'ros.sh').write_text('#!/usr/bin/env bash\n# Composite workspace delegates ABI setup to the sealed, real third-part path.\nsource "'+str(STANDARD/'env/ros.sh')+'"\n')
(ROOT/'patches/cognitive_composite_ros_entry.txt').write_text('New wrapper only: COGNITIVE_STANDARD/env/ros.sh sources sealed third-part absolute entry. Directory symlink + Bash logical cd otherwise computes new session, where inherited prefixes do not exist.\n')
