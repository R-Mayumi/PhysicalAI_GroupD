import difflib,hashlib,json
from ops import ROOT,STANDARD,ACTION,BASE
entry=ROOT/'scripts/native_env.sh';impl=ACTION/'evidence/A03_R06/implementation';e=ROOT/'evidence/L22'
assert json.loads((ROOT/'evidence/L21/summary/result.json').read_text())['status']=='PASS'
for name in ['debug','formal']:(e/name).mkdir(parents=True)
(e/'P01.status').write_text('PASS\n')
(e/'P01_LOCAL_PROVENANCE.json').write_text(json.dumps(dict(p01_actual='evidence/L21/p01-02/verification.json',p01_sha256=hashlib.sha256((ROOT/'evidence/L21/p01-02/verification.json').read_bytes()).hexdigest(),fixture_actual='evidence/L21/summary/result.json'),indent=2))
ledger=[]
for name,replacements in {
 'run_trial.sh': [('e=/home/spic/DTEAM_GO2_ACTION/evidence/A03_R06','source "'+str(entry)+'"\ne="'+str(e)+'"'),('std=/home/spic/DTEAM_GO2_STANDARD','std="'+str(STANDARD)+'"'),('"$e/implementation/supervisor.sh"','"'+str(impl/'supervisor.sh')+'"')],
 'supervisor.sh': [('project=/home/spic/DTEAM_GO2_ACTION','source "'+str(entry)+'"\nproject="'+str(ACTION)+'"'),('e="$project/evidence/A03_R06"','e="'+str(e)+'"'),('impl="$e/implementation"','impl="$project/evidence/A03_R06/implementation"')]
}.items():
    path=impl/name;before=path.read_text();after=before
    for old,new in replacements:assert old in after;after=after.replace(old,new)
    path.write_text(after)
    patch=ROOT/'patches'/('L22_'+name+'.patch')
    patch.write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+name,tofile='b/'+name)))
    ledger.append(dict(path=str(path.relative_to(ROOT)),before_sha256=hashlib.sha256(before.encode()).hexdigest(),after_sha256=hashlib.sha256(after.encode()).hexdigest(),patch=str(patch.relative_to(ROOT))))
(e/'native_changes.json').write_text(json.dumps(ledger,indent=2))
files=sorted([*impl.glob('*'),*(ACTION/'src').glob('*.py'),entry])
(e/'NATIVE_IMPLEMENTATION_FREEZE.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT))+'\n' for p in files if p.is_file()))
