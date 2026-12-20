"""Build admission from the recorder and controller in the current trial."""
import csv
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from geometry import boxes, corridor, radius, Z_MIN

out, session, sim, launch, recorder, scene = sys.argv[1:]
out = Path(out)
scene = Path(scene)
obstacles = boxes(scene)
collision_radius = radius(scene.with_name("go2.xml"))
front = min(box[0] for box in obstacles)
from g05_config import OBSERVATION_MAX_AGE_S as MAX_AGE
acquisition_start = time.monotonic()
wait_start = None
reference = None
last_mono = None
header = (out/"motion_trace.csv").open().readline().strip().split(",")

def alive(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")",1)[1].split()[0] not in ("Z","X")
    except (FileNotFoundError, ProcessLookupError):
        return False

def publish(state):
    # Only this monitor writes either path, within the new per-trial run.
    tmp = out/"readiness.next"
    with tmp.open("x") as stream:
        json.dump(state,stream,allow_nan=False)
    os.replace(tmp,out/"readiness.json")

def records(path, full=False):
    with path.open("rb") as stream:
        if not full and stream.seek(0,2) > 32768:
            stream.seek(-32768,2)
        else:
            stream.seek(0)
        stream.readline()
        return list(csv.DictReader(
            (line.decode() for line in stream if line.endswith(b"\n")),fieldnames=header))

def posture(row):
    return row["z"] >= .30 and abs(row["roll_deg"]) <= 20 and abs(row["pitch_deg"]) <= 20

with (out/"readiness_trace.jsonl").open("x",buffering=1) as evidence:
    while not (out/"stop.request").exists():
        rows = records(out/"motion_trace.csv")
        row = next((r for r in reversed(rows) if r["event"]=="STATE"),None)
        now = time.monotonic_ns()
        wall = time.time_ns()
        if row is None:
            time.sleep(.035)
            continue
        actual = {k:float(row[k]) for k in ("x","y","z","vx","vy","roll_deg","pitch_deg","yaw_deg")}
        sample = float(row["time_monotonic"])
        mono = round(sample * 1e9)
        age = (now - mono)/1e9
        switches = re.findall(r"Switched from .*? to ([^\r\n]+)",(out/"controller.log").read_text(errors="replace"))
        fsm = switches[-1] if switches else None
        speed = math.hypot(actual["vx"],actual["vy"])
        if reference is None and sample >= acquisition_start and 0 <= age <= MAX_AGE:
            reference = (actual["x"],actual["y"])
            wait_start = sample
        rx = reference[0] if reference else actual["x"]
        ry = reference[1] if reference else actual["y"]
        geometry = corridor(obstacles,collision_radius,rx,ry,actual["x"],actual["y"])
        minimum_clearance = min(b["x_separation_m"] for b in geometry)
        clear = minimum_clearance > 0 and actual["z"] >= Z_MIN and abs(actual["y"]-ry) <= .100
        live_sim, live_ctl = alive(sim), alive(launch)
        valid = live_sim and live_ctl and alive(recorder) and posture(actual) and 0 <= age <= MAX_AGE and fsm in ("fixed stand","trotting")
        if last_mono is not None and mono > last_mono and (mono-last_mono)/1e9 > MAX_AGE:
            abnormal = "STATE_RECEIVE_GAP"
        elif not valid:
            abnormal = "OBSERVATION_AGE_HEALTH_OR_POSTURE"
        elif not clear:
            abnormal = "MOVEMENT_CORRIDOR_UNVERIFIED"
        else:
            abnormal = None
        if wait_start is None:
            time.sleep(.035)
            continue
        if (out/"monitor.abort").exists():
            abnormal = "PRIOR_MONITOR_ABORT"
        state = dict(origin="supervised_simulator",session=session,netns=os.readlink("/proc/self/ns/net"),
                     monotonic_ns=mono,timestamp_ns=wall-(now-mono),sample_age_s=age,
                     simulator_ready=live_sim,controller_ready=live_ctl,observation_valid=valid and not abnormal,
                     scene_verified=True,corridor_clear=clear,standing=posture(actual) and fsm=="fixed stand",
                     stationary=speed<=.01,prior_abnormal=bool(abnormal),stop_pending=(out/"stop.request").exists(),
                     pose=actual, fsm=fsm, observed_wall_ns=wall, observed_mono_ns=now,
                     timestamp_ns_source="ROS receive monotonic aligned to wall at read",
                     min_x_clearance_m=minimum_clearance, robot_collision_radius_m=collision_radius)
        evidence.write(json.dumps(state,allow_nan=False)+"\n")
        publish(state)
        if abnormal:
            with (out/"monitor.abort").open("x") as f:
                f.write(abnormal+"\n")
            break
        last_mono = mono
        if not (out/"initial_wait.json").exists() and sample - wait_start >= 5.1:
            wait = [r for r in records(out/"motion_trace.csv",True) if float(r["time_monotonic"])>=wait_start]
            stamps = [float(r["time_monotonic"]) for r in wait if r["event"]=="STATE"]
            vals = [{k:float(r[k]) for k in ("x","y","z","vx","vy","roll_deg","pitch_deg")}
                    for r in wait if r["event"]=="STATE"]
            drift = max(math.hypot(a["x"]-vals[0]["x"],a["y"]-vals[0]["y"]) for a in vals)
            z_range = max(a["z"] for a in vals)-min(a["z"] for a in vals)
            speed_max = max(math.hypot(a["vx"],a["vy"]) for a in vals)
            gaps = max([stamps[0]-wait_start,*(y-x for x,y in zip(stamps,stamps[1:]))])
            positive = sum(r["event"]=="INPUT" and float(r["ly"])>0 for r in wait)
            dispatches = int((out/"DISPATCH_TRACE.jsonl").exists() or (out/"evaluation").exists())
            passed = (stamps[-1]-stamps[0]>=5 and gaps<=MAX_AGE and fsm=="fixed stand" and all(posture(a) for a in vals)
                      and drift<=.005 and z_range<=.005 and speed_max<=.01 and positive==dispatches==0)
            report = dict(pass_=passed,observation_acquisition_s=wait_start-acquisition_start,first_mono_s=stamps[0],last_mono_s=stamps[-1],duration_s=stamps[-1]-stamps[0],
                          state_samples=len(stamps),max_state_gap_s=gaps,xy_drift_m=drift,z_range_m=z_range,
                          speed_max_m_s=speed_max,positive_inputs=positive,dispatches=dispatches,
                          stand_fsm=fsm,starting_x=rx,starting_y=ry,goal_x=rx+.50,min_x_clearance_m=minimum_clearance,boxes=geometry)
            with (out/"initial_wait.tmp").open("x") as f:
                json.dump(report,f,indent=2)
            (out/"initial_wait.tmp").rename(out/"initial_wait.json")
            if not passed:
                with (out/"monitor.abort").open("x") as f:
                    f.write("INITIAL_WAIT_FAILED\n")
                break
        time.sleep(.035)
