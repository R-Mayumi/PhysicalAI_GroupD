"""Read-only G04 dashboard fed by a G05 session, without DDS access."""
import json
import os
from pathlib import Path
import sys
import threading
import time

G04=Path(os.environ["DFRT_G04_ROOT"])
sys.path.insert(0,str(G04))
from execution.g05_config import OBSERVATION_MAX_AGE_S
from go2_presentation import Dashboard, ThreadingHTTPServer, go2_camera, make_handler

def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}

def fresh(sample,key,limit):
    stamp=sample.get(key)
    return type(stamp) is int and 0<=time.monotonic_ns()-stamp<=limit*1e9

class VirtualDashboard(Dashboard):
    def __init__(self,out):
        super().__init__(False)
        self.out=out
        self.session_id=out.name

    def snapshot(self,frames):
        state=super().snapshot(frames)
        snap=load(self.out/"snapshot.json")
        ready=load(self.out/"readiness.json")
        view=(self.out/"view.ready").exists()
        same_session=(snap.get("session_id")==self.session_id and
                      (view or (ready.get("session")==self.session_id and snap.get("netns")==ready.get("netns"))))
        valid=(same_session and snap.get("validity")=="valid"
               and fresh(snap,"monotonic_ns",OBSERVATION_MAX_AGE_S) and not (self.out/"status.exit").exists())
        robot=snap.get("robot") if valid else None
        action=load(self.out/"interface.json")
        result=load(self.out/f"{self.session_id}.result.json")
        uwb=load(self.out/"uwb.json")
        active_uwb=fresh(uwb,"mono_ns",.8) and uwb.get("session_id")==self.session_id
        position=(robot or {}).get("position_m",{})
        fsm=ready.get("fsm","FIXEDSTAND 起動済み" if view else "受信待ち") if valid else "状態未取得・失効"
        pose=(robot or {}).get("orientation_deg",{})
        speed=(robot or {}).get("velocity_mps",{})
        metrics=load(self.out/"shown-result.json") or result
        status=metrics.get("status")
        result_line=" / ".join(str(metrics[k]) for k in ("status","reason") if metrics.get(k) is not None)
        if "distance_m" in metrics and metrics["distance_m"] is not None:
            result_line+=f" / ΔX {metrics['distance_m']} m"
        state.update(robot_connected=valid,robot=robot,controllers=snap.get("controllers") if valid else None,
            session_id=self.session_id, action_result=metrics or result or None, observation=snap.get("observed_at_utc") if valid else None,
            motion={"label":fsm,"code":None},
            voice={"text":action.get("text"),"source":action.get("source"),"intent":action.get("tool"),
                   "functions":[action["tool"]] if action.get("tool") else []},
            camera={"ready":False,"error":"MuJoCo映像は別のViewerウィンドウ"},
            uwb={"distance":uwb.get("distance") if active_uwb else None,"label":uwb.get("zone","") if active_uwb else "受信待ち・失効"},
            speech={"text":"ここだよ","target":"WSLg 再生中" if active_uwb and uwb.get("playing") else "WSLg 最終通知","time":uwb["last_audio_at"]} if uwb.get("last_audio_at") else None,
            services={"owner":{"label":"仮想UWB・Owner Call","detail":f"通知 {uwb.get('alerts',0)} 回" if active_uwb else "観測待ち"}},
            events=[{"message":v,"time":snap.get("observed_at_utc")} for v in (result_line,
                   ("位置[m] " + json.dumps(position) + " / 速度[m/s] " + json.dumps(speed) + " / 姿勢[deg] " + json.dumps(pose)) if robot else "") if v and snap.get("observed_at_utc")])
        form=load(self.out/"formal.json")
        state["formal"]=form
        terminal=load(self.out/"physical-terminal.json")
        recent_time=state.get("observation") or snap.get("observed_at_utc")
        if recent_time and not valid:
            if terminal:
                state["events"].append({"message":f"保存済み実測: {terminal['action_result']['status']} / ΔX {terminal['action_result'].get('distance_m')} m", "time":recent_time})
            if result_line:
                state["events"].append({"message":result_line, "time":recent_time})
        if form and recent_time:
            for line in reversed([f"Task {form.get('status','入力受付')}: {form.get('reason','')}",
                                  str(form.get("formula","")),str(form.get("plan",""))]):
                if line:state["events"].insert(0,{"message":line,"time":recent_time})
        return state

def start(out):
    dashboard=VirtualDashboard(out)
    html=(G04/"make_code/presentation.html").read_text().replace("Go2データを受信中","仮想Go2の実測状態を受信中").replace("Go2の受信待ち","仮想Go2の観測待ち")
    server=ThreadingHTTPServer(("127.0.0.1",8765),make_handler(dashboard,go2_camera.Frames(),html.encode(),None))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server
