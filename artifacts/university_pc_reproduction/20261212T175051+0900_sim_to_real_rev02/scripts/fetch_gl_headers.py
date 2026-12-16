import hashlib
import json
import re
import urllib.request
from ops import ROOT, run
url='https://archive.ubuntu.com/ubuntu/pool/main/libg/libglvnd/'
with urllib.request.urlopen(url,timeout=30) as r:html=r.read().decode()
(ROOT/'downloads/ubuntu_libglvnd_index.html').write_text(html)
names=sorted(set(re.findall(r'href="((?:libgl-dev|libglx-dev|libegl-dev|libglvnd-dev)_1\.4\.0-1_amd64\.deb)"',html)))
assert len(names)==4,names
manifest=[]
for name in names:
    with urllib.request.urlopen(url+name,timeout=60) as r:data=r.read()
    path=ROOT/'downloads'/name;path.write_bytes(data)
    manifest.append({'url':url+name,'sha256_observed':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    run('l02_gl_headers_extract_'+name.split('_')[0],['dpkg-deb','-x',path,ROOT/'prefix/glfw'])
(ROOT/'downloads/ubuntu_gl_headers_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
