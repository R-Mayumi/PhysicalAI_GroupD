"""Use explicit official package URLs after the directory index returned 403."""
import hashlib
import json
import urllib.request
from ops import ROOT, run
manifest=[]
for name in ['libgl-dev','libglx-dev','libegl-dev','libglvnd-dev']:
    filename=name+'_1.4.0-1_amd64.deb'
    for host in ['archive.ubuntu.com','jp.archive.ubuntu.com']:
        url='https://'+host+'/ubuntu/pool/main/libg/libglvnd/'+filename
        try:
            with urllib.request.urlopen(url,timeout=30) as r:data=r.read()
            break
        except Exception as e:
            manifest.append({'url':url,'result':str(e)})
    else:raise RuntimeError(filename)
    path=ROOT/'downloads'/filename;path.write_bytes(data)
    manifest.append({'url':url,'sha256_observed':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    run('l02_gl_headers_extract_retry01_'+name,['dpkg-deb','-x',path,ROOT/'prefix/glfw'])
    (ROOT/'downloads/ubuntu_gl_headers_retry01_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
