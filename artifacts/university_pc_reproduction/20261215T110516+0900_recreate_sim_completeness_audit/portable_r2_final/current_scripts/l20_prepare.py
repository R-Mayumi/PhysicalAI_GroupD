import difflib,json
from ops import ROOT,PERCEPTION
path=PERCEPTION/'src/isolated.sh';before=path.read_text();after=before.replace('w=$1 s=$2 c=$3 out=$4 outer=$5','source "'+str(ROOT/'scripts/native_env.sh')+'"\nw=$1 s=$2 c=$3 out=$4 outer=$5')
assert before!=after;path.write_text(after)
(ROOT/'patches/perception_native_environment.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/src/isolated.sh',tofile='b/src/isolated.sh')))
