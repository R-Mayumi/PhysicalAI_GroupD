"""Archive transfer instead of timed-out Git tag discovery; official pinned tags."""
import hashlib
import json
from pathlib import Path
import tarfile
import urllib.request
from ops import ROOT
manifest=[]
for name,repo,tag in [('rsl','PickNikRobotics/RSL','1.1.0'),('cpp_polyfills','PickNikRobotics/cpp_polyfills','1.0.2')]:
    url=f'https://codeload.github.com/{repo}/tar.gz/refs/tags/{tag}'
    with urllib.request.urlopen(url,timeout=60) as r:data=r.read()
    path=ROOT/'downloads'/(name+'-'+tag+'.tar.gz');path.write_bytes(data)
    dest=ROOT/'dependency_sources'/name;dest.mkdir()
    with tarfile.open(path) as t:
        headers=t.pax_headers
        for m in t.getmembers():
            parts=Path(m.name).parts
            assert not Path(m.name).is_absolute() and '..' not in parts and not m.issym() and not m.islnk()
            if len(parts)<2:continue
            m.name=str(Path(*parts[1:]));t.extract(m,dest,filter='data')
    manifest.append({'repo':'https://github.com/'+repo,'tag':tag,'url':url,
        'sha256_observed':hashlib.sha256(data).hexdigest(),'archive_pax':headers})
    (ROOT/'downloads/helper_tarballs_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
