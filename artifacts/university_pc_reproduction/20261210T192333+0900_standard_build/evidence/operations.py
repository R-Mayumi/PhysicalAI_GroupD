"""Logged build commands for this isolated reproduction session."""
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
from pathlib import Path
import subprocess

RUN = Path(__file__).resolve().parent.parent
EVIDENCE = RUN/'evidence'
STANDARD = RUN/'workspaces/DTEAM_GO2_STANDARD'


def run(label, argv, cwd=None, env=None, timeout=180, required=True, input=None):
    start = datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()
    try:
        result = subprocess.run([str(arg) for arg in argv], cwd=cwd or STANDARD,
                                env=env, input=input, text=True, capture_output=True,
                                timeout=timeout)
        code, stdout, stderr = result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired as error:
        code = 124
        stdout, stderr = error.stdout or b'', error.stderr or b''
        if isinstance(stdout,bytes): stdout=stdout.decode(errors='replace')
        if isinstance(stderr,bytes): stderr=stderr.decode(errors='replace')
        stderr += '\nTIMEOUT\n'
    except FileNotFoundError as error:
        code, stdout, stderr = 127, '', str(error)
    (EVIDENCE/f'{label}.stdout.txt').write_text(stdout)
    (EVIDENCE/f'{label}.stderr.txt').write_text(stderr)
    with (EVIDENCE/'commands.jsonl').open('a') as stream:
        stream.write(json.dumps({'label':label,'argv':[str(arg) for arg in argv],
                                 'cwd':str(cwd or STANDARD),'started_jst':start,
                                 'finished_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),
                                 'exit_code':code},ensure_ascii=False)+'\n')
    print(json.dumps({'label':label,'exit_code':code}),flush=True)
    if required and code: raise RuntimeError(f'{label} failed, exit {code}; see evidence')
    return code, stdout, stderr


def clean_environment():
    env = {key:value for key,value in os.environ.items()
           if key in {'HOME','USER','LANG','LC_ALL','DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','XAUTHORITY'}}
    env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
               GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PIP_CONFIG_FILE='/dev/null')
    return env
