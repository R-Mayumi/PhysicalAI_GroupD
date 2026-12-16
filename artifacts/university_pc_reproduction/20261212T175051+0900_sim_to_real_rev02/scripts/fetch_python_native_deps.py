"""Local-only build dependencies with repository/URL/hash evidence."""
import hashlib
import json
import lzma
import urllib.request
from ops import ROOT, UNDERLAY, run, clean_env
manifest=[]
index_url='https://archive.ubuntu.com/ubuntu/dists/noble/main/binary-amd64/Packages.xz'
with urllib.request.urlopen(index_url,timeout=60) as r:data=r.read()
packages=lzma.decompress(data).decode()
(ROOT/'downloads/ubuntu_noble_main_Packages.xz').write_bytes(data)
for name in ['libcap-dev','libdw-dev','libelf-dev']:
    block=next(b for b in packages.split('\n\n') if b.startswith('Package: '+name+'\n'))
    fields={line.split(': ',1)[0]:line.split(': ',1)[1] for line in block.splitlines() if ': ' in line and not line.startswith(' ')}
    url='https://archive.ubuntu.com/ubuntu/'+fields['Filename']
    with urllib.request.urlopen(url,timeout=60) as r:data=r.read()
    assert hashlib.sha256(data).hexdigest()==fields['SHA256']
    dest=ROOT/'downloads'/fields['Filename'].split('/')[-1];dest.write_bytes(data)
    run('l07_native_extract_'+name,['dpkg-deb','-x',dest,ROOT/'prefix/native_dev'])
    manifest.append({'package':name,'version':fields['Version'],'url':url,'sha256':fields['SHA256'],'hash_source':index_url})
env=clean_env()
run('l07_python_build_dependencies_download',[UNDERLAY/'bin/python','-B','-m','pip','download','--no-deps',
    '--dest',ROOT/'downloads','typeguard==4.4.4','empy==3.3.4'],env=env,timeout=120)
inputs=[next((ROOT/'downloads').glob('typeguard-4.4.4-*.whl')),next((ROOT/'downloads').glob('empy-3.3.4*'))]
run('l07_python_build_dependencies_install',[UNDERLAY/'bin/python','-B','-m','pip','install','--no-deps','--no-index',
    '--no-build-isolation','--no-compile','--target',ROOT/'prefix/python_deps',*inputs],env=env,timeout=120)
for p in inputs:manifest.append({'path':str(p),'sha256_observed':hashlib.sha256(p.read_bytes()).hexdigest()})
(ROOT/'downloads/python_native_dependencies.json').write_text(json.dumps(manifest,indent=2)+'\n')
