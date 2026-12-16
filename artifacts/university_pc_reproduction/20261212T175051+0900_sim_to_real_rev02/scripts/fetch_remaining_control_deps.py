"""Official ROS/C++ helpers and Ubuntu dev headers into the isolated work tree."""
import hashlib
import json
import lzma
import re
import urllib.request
from ops import ROOT, UNDERLAY, run, clean_env
manifest=[]
for name,url,preferred in [
    ('rsl','https://github.com/PickNikRobotics/RSL.git',['1.1.0','v1.1.0']),
    ('cpp_polyfills','https://github.com/PickNikRobotics/cpp_polyfills.git',['1.0.2','1.2.0'])]:
    _,stdout,_=run('fetch_'+name+'_tags',['git','ls-remote','--tags',url],timeout=60)
    tags={line.split('refs/tags/')[-1] for line in stdout.splitlines() if '^{}' not in line}
    tag=next(t for t in preferred if t in tags)
    dest=ROOT/'dependency_sources'/name
    run('fetch_'+name+'_source',['git','clone','--depth','1','--branch',tag,url,dest],timeout=180)
    _,head,_=run('fetch_'+name+'_source_commit',['git','-C',dest,'rev-parse','HEAD'])
    manifest.append({'url':url,'tag':tag,'commit':head.strip()})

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
    run('l07_extract_'+name,['dpkg-deb','-x',dest,ROOT/'prefix/native_dev'])
    manifest.append({'package':name,'version':fields['Version'],'url':url,'sha256':fields['SHA256'],
                     'expected_sha256_source':index_url})
env=clean_env()
run('l07_typeguard_download',[UNDERLAY/'bin/python','-B','-m','pip','download','--no-deps',
    '--dest',ROOT/'downloads','typeguard==4.4.4'],env=env,timeout=90)
wheel=next((ROOT/'downloads').glob('typeguard-4.4.4-*.whl'))
run('l07_typeguard_local_install',[UNDERLAY/'bin/python','-B','-m','pip','install','--no-deps','--no-index',
    '--no-compile','--target',ROOT/'prefix/python_deps',wheel],env=env,timeout=60)
manifest.append({'pypi':'typeguard','version':'4.4.4','sha256_observed':hashlib.sha256(wheel.read_bytes()).hexdigest()})
(ROOT/'downloads/remaining_control_dependencies.json').write_text(json.dumps(manifest,indent=2)+'\n')
