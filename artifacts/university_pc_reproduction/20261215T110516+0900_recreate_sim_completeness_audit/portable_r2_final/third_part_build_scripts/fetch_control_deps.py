"""Pinned official Humble source dependencies; no host package installation."""
import json
from ops import ROOT, run
sources=ROOT/'dependency_sources'
manifest=[]
for name,url,tag in [
    ('ros2_controllers','https://github.com/ros-controls/ros2_controllers.git','2.54.1'),
    ('realtime_tools','https://github.com/ros-controls/realtime_tools.git','2.15.1'),
    ('generate_parameter_library','https://github.com/PickNikRobotics/generate_parameter_library.git','0.5.0'),
    ('backward_ros','https://github.com/pal-robotics/backward_ros.git','1.0.8'),
    ('xacro','https://github.com/ros/xacro.git','2.0.13'),
    ('control_msgs','https://github.com/ros-controls/control_msgs.git','4.8.0')]:
    code,_,_=run('fetch_'+name+'_source',['git','clone','--depth','1','--branch',tag,url,sources/name],timeout=180,required=False)
    if code:
        manifest.append({'url':url,'tag':tag,'result':'FAIL; see fetch log'});continue
    _,head,_=run('fetch_'+name+'_source_commit',['git','-C',sources/name,'rev-parse','HEAD'])
    manifest.append({'url':url,'tag':tag,'commit':head.strip()})
(ROOT/'downloads/control_dependency_sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
