#!/usr/bin/env python3
"""One-session read-only audit. Never loads robot clients or creates DDS nodes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
COMMANDS = OUT / 'commands.jsonl'


def run(label, argv, timeout=30, cwd=None, env=None):
    start = datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
        code, stdout, stderr = p.returncode, p.stdout, p.stderr
    except FileNotFoundError as error:
        code, stdout, stderr = 127, '', str(error)
    except subprocess.TimeoutExpired as error:
        code = 124
        stdout = error.stdout or ''
        stderr = error.stderr or ''
        stdout = stdout.decode(errors='replace') if isinstance(stdout, bytes) else stdout
        stderr = stderr.decode(errors='replace') if isinstance(stderr, bytes) else stderr
        stderr += '\nTIMEOUT'
    (OUT / f'{label}.stdout.txt').write_text(stdout)
    (OUT / f'{label}.stderr.txt').write_text(stderr)
    with COMMANDS.open('a') as stream:
        stream.write(json.dumps({'label': label, 'argv': argv,
                                 'cwd': str(cwd or ROOT), 'started_jst': start,
                                 'finished_jst': datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),
                                 'exit_code': code}, ensure_ascii=False) + '\n')
    print(json.dumps({'label': label, 'exit_code': code}), flush=True)
    return code, stdout, stderr


if __name__ == '__main__':
    commands = [
        ('os', ['cat', '/etc/os-release']),
        ('kernel', ['uname', '-srmo']),
        ('cpu', ['lscpu']),
        ('memory', ['free', '-b']),
        ('disk', ['df', '-B1', str(ROOT)]),
        ('filesystem', ['stat', '-f', '-c', '%T', str(ROOT)]),
        ('pci', ['lspci', '-nnk']),
        ('python_system', ['/usr/bin/python3', '--version']),
        ('git', ['git', '--version']),
        ('cmake', ['cmake', '--version']),
        ('compiler', ['c++', '--version']),
        ('vulkan', ['vulkaninfo', '--summary']),
        ('glx', ['glxinfo', '-B']),
        ('gpu_nvidia', ['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader']),
        ('processes_before', ['ps', '-eo', 'pid,ppid,uid,comm,rss']),
        ('sockets_before', ['ss', '-H', '-lntu']),
        ('interfaces_before', ['ip', '-j', 'link', 'show']),
        ('time_status', ['timedatectl', 'show', '-p', 'NTPSynchronized', '-p', 'NTP', '-p', 'Timezone', '-p', 'LocalRTC']),
        ('unshare_version', ['unshare', '--version']),
        ('packages_system', ['dpkg-query', '-W', '-f=${Package}\t${Version}\n', 'python3*', '*mujoco*', '*cyclone*', '*fastrtps*', '*fastdds*', 'ros-*', '*vulkan*', '*mesa*']),
    ]
    for label, argv in commands:
        run(label, argv)

    selected = ['DISPLAY', 'WAYLAND_DISPLAY', 'XDG_SESSION_TYPE', 'ROS_DISTRO',
                'ROS_DOMAIN_ID', 'ROS_LOCALHOST_ONLY', 'RMW_IMPLEMENTATION']
    facts = {'environment': {key: os.environ.get(key) for key in selected},
             'executables': {key: shutil.which(key) for key in
                             ['python3','python3.10','git','cmake','c++','ros2','colcon','ollama',
                              'llama-server','unshare','ip','vulkaninfo','glxinfo','docker','podman']},
             'existing_paths': {str(p): p.exists() for p in
                                [Path('/opt/ros'), Path('/home/scg-hp2/miniforge3/envs/ros_ai'),
                                 Path('/home/scg-hp2/ros_ai_workspace')]},
             'namespaces': {name: os.readlink(f'/proc/self/ns/{name}') for name in ['user','net','pid','mnt']}}
    for name in ['DTEAM_GO2_STANDARD','DTEAM_GO2_COGNITIVE','DTEAM_GO2_PERCEPTION','DTEAM_GO2_ACTION']:
        facts['existing_paths'][f'/home/scg-hp2/{name}'] = Path('/home/scg-hp2', name).exists()
    (OUT/'environment.json').write_text(json.dumps(facts, ensure_ascii=False, indent=2)+'\n')

    probe = '''import importlib.metadata as m, json, sys
names=['numpy','mujoco','jsonschema','rclpy','ros2cli','ros2launch','colcon-core','cyclonedds','unitree-sdk2py','torch','opencv-python','glfw','PyOpenGL']
result={'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'python':sys.version,'packages':{}}
for name in names:
 try: result['packages'][name]=m.version(name)
 except m.PackageNotFoundError: result['packages'][name]=None
print(json.dumps(result,ensure_ascii=False,indent=2))'''
    pythons = [('system', Path('/usr/bin/python3')),
               ('ros_ai', Path('/home/scg-hp2/miniforge3/envs/ros_ai/bin/python'))]
    pythons += [(name.replace('.', ''), ROOT/name/'bin/python')
                for name in ['.venv','.venv-ai','.venv-physical-ai','.venv-mcp']]
    for name, python in pythons:
        if python.exists():
            run(f'python_metadata_{name}', [str(python), '-B', '-c', probe])

    # Search only the directory containing the university instruction, no symlinks.
    found = []
    for current, dirs, files in os.walk(ROOT/'docs', followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(current)/d).is_symlink()]
        for name in files:
            if name.lower().endswith(('.zip','.sha256')) or 'MANIFEST' in name.upper() or '配布台帳' in name:
                path = Path(current)/name
                if not path.is_symlink():
                    found.append({'path': str(path), 'bytes': path.stat().st_size,
                                  'sha256': hashlib.file_digest(path.open('rb'),'sha256').hexdigest()})
    (OUT/'delivery_search.json').write_text(json.dumps({'scope':str(ROOT/'docs'),'symlinks_followed':False,
                                                     'files':found,'trusted_expected_hashes_available':False},ensure_ascii=False,indent=2)+'\n')
