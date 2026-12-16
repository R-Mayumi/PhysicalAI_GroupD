"""Append-only command evidence for sim-to-real Rev0.2."""
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
from pathlib import Path
import signal
import subprocess

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / 'workspaces/DTEAM_GO2_STANDARD'
OLD = ROOT.parent / '20261210T192333+0900_standard_build'
UNDERLAY = Path('/home/scg-hp2/miniforge3/envs/ros_ai')
EVIDENCE = ROOT / 'evidence'

def clean_env():
    env = {k:v for k,v in os.environ.items() if k in
           {'HOME','USER','LANG','LC_ALL','DISPLAY','WAYLAND_DISPLAY','XDG_RUNTIME_DIR','XAUTHORITY'}}
    env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin', PYTHONNOUSERSITE='1',
               PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0',
               MPLCONFIGDIR=str(ROOT/'cache/matplotlib'),
               XDG_CACHE_HOME=str(ROOT/'cache'))
    return env

def run(label, argv, cwd=None, env=None, timeout=180, required=True, input=None):
    label = os.environ.get('SIM_REAL_COMMAND_PREFIX', '') + label
    out, err = EVIDENCE/(label+'.stdout.txt'), EVIDENCE/(label+'.stderr.txt')
    assert not out.exists() and not err.exists(), label
    started = datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()
    with out.open('x') as stdout, err.open('x') as stderr:
        try:
            proc = subprocess.Popen([str(x) for x in argv], cwd=cwd or STANDARD,
                                    env=env or clean_env(), stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
                                    stdout=stdout, stderr=stderr, text=True, start_new_session=True)
            try:
                proc.communicate(input=input, timeout=timeout)
                code = proc.returncode
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                code = 124
                stderr.write('\nTIMEOUT; owned process group collected\n')
        except OSError as exc:
            code = 127
            stderr.write(str(exc)+'\n')
    record = {'label':label, 'argv':[str(x) for x in argv], 'cwd':str(cwd or STANDARD),
              'started_jst':started, 'finished_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat(),
              'exit_code':code}
    with (EVIDENCE/'commands.jsonl').open('a') as f: f.write(json.dumps(record,ensure_ascii=False)+'\n')
    print(json.dumps({'label':label,'exit_code':code}), flush=True)
    if code and required:
        raise RuntimeError(f'{label}: exit {code}; {err}')
    return code, out.read_text(errors='replace'), err.read_text(errors='replace')

def ros_env(rmw='rmw_fastrtps_cpp'):
    env = clean_env()
    env.update(PATH=str(UNDERLAY/'bin')+':'+env['PATH'], AMENT_PREFIX_PATH=str(UNDERLAY),
               CMAKE_PREFIX_PATH=str(UNDERLAY), LD_LIBRARY_PATH=str(UNDERLAY/'lib'),
               ROS_DOMAIN_ID='1', ROS_LOCALHOST_ONLY='1', RMW_IMPLEMENTATION=rmw,
               ROS_HOME=str(ROOT/'ros_home'), ROS_LOG_DIR=str(ROOT/'ros_logs'))
    Path(env['ROS_HOME']).mkdir(exist_ok=True)
    Path(env['ROS_LOG_DIR']).mkdir(exist_ok=True)
    return env

def status(loop, state, detail):
    p = ROOT/'loop_results.json'
    data=json.loads(p.read_text()) if p.exists() else {}
    data[loop]={'status':state,'detail':detail,'updated_jst':datetime.now(ZoneInfo('Asia/Tokyo')).isoformat()}
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'LOOP_STATUS.md').write_text('# sim-to-real Rev0.2 施工状態\n\n'
        '入力: Downloads/sim-to-real.zip。旧Bと原本は保全。各Loopの証拠は evidence/、報告は reports/。\n\n'
        '| Loop | 状態 | 証拠・次の作業 |\n|---|---|---|\n'+''.join(
        f'| L{i:02d} | {data.get(f"L{i:02d}",{}).get("status","未検証")} | '
        f'{data.get(f"L{i:02d}",{}).get("detail","前提成立後に施工・検収")} |\n' for i in range(1,13)))
