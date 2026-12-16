"""Use distributed normal start/stop, inspect standing, exercise only the own Viewer window."""
import csv
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from ops import ROOT, STANDARD, run, clean_env, status
mode=sys.argv[1];out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
states=json.loads((ROOT/'loop_results.json').read_text())
assert states['L08']['status']=='PASS'
env=clean_env();probe=ROOT/'scripts/viewer_probe'
_,before,_=run('viewer_windows_before',[probe,'list'],env=env)
old_windows={int(line.split()[0]) for line in before.splitlines()}
active=STANDARD/'.simulation/active';current=None
with (out/'normal_start.stdout.txt').open('x') as so,(out/'normal_start.stderr.txt').open('x') as se:
    start=subprocess.Popen(['bash',str(STANDARD/'SIM_START.sh')],cwd=STANDARD,env=env,stdout=so,stderr=se,start_new_session=True)
    stop_code=None
    try:
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            if active.exists():
                current=Path(active.read_text().strip())
                (out/'run_pointer.json').write_text(json.dumps({'mode':mode,'run':str(current)},indent=2)+'\n')
                log=current/'session.log'
                if log.exists() and 'Viewer ready in FIXEDSTAND' in log.read_text(errors='replace'):break
            assert start.poll() is None,('normal startup exited',start.returncode)
            time.sleep(.2)
        else:raise RuntimeError('Normal Viewer readiness timeout')
        assert current is not None
        standing=(current/'standing_test.log').read_text()
        values={k:float(re.search(r'^'+k+r' = ([-0-9.]+)',standing,re.M)[1])
                for k in ['FINAL_Z','Z_RANGE_LAST_3S','XY_DRIFT_LAST_3S','FINAL_ROLL','FINAL_PITCH']}
        assert values['Z_RANGE_LAST_3S']<=.005 and values['XY_DRIFT_LAST_3S']<=.005
        assert values['FINAL_Z']>=.30 and abs(values['FINAL_ROLL'])<=20 and abs(values['FINAL_PITCH'])<=20
        _,viewers,_=run('viewer_windows_ready',[probe,'list'],env=env)
        new=[list(map(int,line.split())) for line in viewers.splitlines() if int(line.split()[0]) not in old_windows]
        assert len(new)==1,new
        wid,pid,width,height=new[0]
        pid_text=(current/'owned_pids.log').read_text()
        assert re.search(r'^simulator='+str(pid)+r'$',pid_text,re.M),('window owner differs from owned simulator',pid_text,new)
        run('viewer_resize',[probe,'resize',wid,'800','600'],env=env)
        time.sleep(1)
        _,resized,_=run('viewer_windows_resized',[probe,'list'],env=env)
        dimensions=next(list(map(int,line.split())) for line in resized.splitlines() if int(line.split()[0])==wid)
        assert dimensions[2:]==[800,600],dimensions
        run('viewer_capture_resized',[probe,'capture',wid,out/'viewer_resized.png'],env=env)
        run('viewer_restore_size',[probe,'resize',wid,width,height],env=env)
        time.sleep(1)
        run('viewer_capture',[probe,'capture',wid,out/'viewer_fixedstand.png'],env=env)
        (out/'standing_and_viewer.json').write_text(json.dumps({'status':'PASS','mode':mode,'run':str(current),
            'monitor_seconds':6,'standing_metrics':values,'viewer':{'window':wid,'namespace_simulator_pid':pid,
            'original_size':[width,height],'resized':[800,600],'operation':'resize only; no keyboard or motion input'}},indent=2)+'\n')
    finally:
        if start.poll() is None:
            stop_code,_,_=run('normal_stop',['bash',STANDARD/'SIM_STOP.sh'],env=env,timeout=55,required=False)
        try:start_code=start.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(start.pid,signal.SIGTERM)
            try:start_code=start.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(start.pid,signal.SIGKILL);start_code=start.wait(timeout=3)
        (out/'normal_exit.json').write_text(json.dumps({'start_exit_code':start_code,'stop_exit_code':stop_code},indent=2)+'\n')
assert start_code==0 and stop_code==0,(start_code,stop_code)
assert not active.exists()
assert current is not None and (current/'status.exit').read_text().strip()=='0'
assert not (current/'remaining_udp.log').read_text().strip()
_,remaining,_=run('viewer_windows_after',[probe,'list'],env=env)
assert wid not in {int(line.split()[0]) for line in remaining.splitlines()}
if mode=='stand':
    status('L09','PASS','配布SIM_START/STOPで固定立位6秒、最後3秒の水平/Z変動各0.005m以下。実姿勢・Viewer表示/resize/終了確認。')
    status('L11','進行中','通常Viewer表示・resize・正常停止に成功。L10完了後に独立再起動とENV-04を再確認する。')
else:
    status('L11','PASS','通常起動・表示・resize・停止と、独立再起動後のController active/12関節/有限odometer・IMU・固定立位を確認。')
