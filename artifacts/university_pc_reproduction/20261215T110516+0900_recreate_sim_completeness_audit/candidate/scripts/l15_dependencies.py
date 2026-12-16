"""Extract distro development assets into an independent prefix; no package installation."""
import hashlib,json,subprocess,urllib.request
from ops import ROOT,run,BASE,clean_env,evidence
prefix=ROOT/'prefix/vulkan';prefix.mkdir()
records=[]
for package in ['libvulkan-dev','glslc','libshaderc1','spirv-headers']:
    raw=subprocess.check_output(['apt-cache','show',package],text=True).split('\n\n')[0]
    values=dict(line.split(': ',1) for line in raw.splitlines() if ': ' in line and not line.startswith(' '))
    url='https://archive.ubuntu.com/ubuntu/'+values['Filename']
    dest=ROOT/'downloads'/values['Filename'].split('/')[-1]
    with urllib.request.urlopen(url,timeout=60) as response,dest.open('xb') as f:
        while chunk:=response.read(1024*1024):f.write(chunk)
    actual=hashlib.sha256(dest.read_bytes()).hexdigest();assert actual==values['SHA256']
    run('L15','extract_'+package,['dpkg-deb','-x',dest,prefix])
    records.append(dict(package=package,version=values['Version'],url=url,bytes=dest.stat().st_size,sha256=actual,metadata=raw))
(prefix/'usr/lib/x86_64-linux-gnu/libvulkan.so.1').symlink_to('/lib/x86_64-linux-gnu/libvulkan.so.1')
(evidence('L15')/'vulkan_dependency_ledger.json').write_text(json.dumps(records,indent=2))
env=clean_env();env['LD_LIBRARY_PATH']=str(prefix/'usr/lib/x86_64-linux-gnu')
run('L15','glslc_version',[prefix/'usr/bin/glslc','--version'],env=env)
run('L15','vulkan_info',['vulkaninfo','--summary'],env=env)
