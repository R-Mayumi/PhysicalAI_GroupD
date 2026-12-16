"""Fetch official upstream dependencies into this session, never install on host."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request
from ops import ROOT, run

downloads=ROOT/'downloads'
url='https://archive.ubuntu.com/ubuntu/pool/universe/g/glfw3/'
with urllib.request.urlopen(url,timeout=30) as r:html=r.read().decode()
(downloads/'ubuntu_glfw3_index.html').write_text(html)
matches=sorted(set(re.findall(r'href="(libglfw3(?:-dev)?_3\.3\.6-[^"/]+_amd64\.deb)"',html)))
assert len(matches)>=2,matches
records=[]
for name in matches:
    if (downloads/name).exists():continue
    with urllib.request.urlopen(url+name,timeout=60) as r:data=r.read()
    (downloads/name).write_bytes(data)
    records.append({'url':url+name,'path':str(downloads/name),'sha256_observed':hashlib.sha256(data).hexdigest(),
                    'bytes':len(data),'provenance':'Ubuntu official archive; independent extraction only'})
(downloads/'ubuntu_glfw3_manifest.json').write_text(json.dumps(records,indent=2)+'\n')
sources=ROOT/'dependency_sources';sources.mkdir(exist_ok=True)
for name,upstream,tag in [
    ('rosidl_dds','https://github.com/ros2/rosidl_dds.git','0.8.1'),
    ('ros2_control','https://github.com/ros-controls/ros2_control.git','2.54.4')]:
    run('fetch_'+name,['git','clone','--depth','1','--branch',tag,upstream,sources/name],timeout=180)
    _,head,_=run('fetch_'+name+'_commit',['git','-C',sources/name,'rev-parse','HEAD'])
    records.append({'url':upstream,'tag':tag,'commit':head.strip()})
for name,url in [('ros2_controllers','https://github.com/ros-controls/ros2_controllers.git'),
                 ('realtime_tools','https://github.com/ros-controls/realtime_tools.git'),
                 ('generate_parameter_library','https://github.com/PickNikRobotics/generate_parameter_library.git'),
                 ('backward_ros','https://github.com/pal-robotics/backward_ros.git'),
                 ('xacro','https://github.com/ros/xacro.git')]:
    run('fetch_'+name+'_tags',['git','ls-remote','--tags',url],timeout=60,required=False)
(downloads/'dependency_sources_manifest.json').write_text(json.dumps(records,indent=2)+'\n')
print('Official dependency downloads and tag inventories completed.',flush=True)
