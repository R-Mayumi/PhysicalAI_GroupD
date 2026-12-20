"""Execute the frozen skill only in an explicitly enabled physical session."""
import csv
from dataclasses import asdict
import math
import os
from pathlib import Path
import signal
import subprocess
import time

from g05_config import OBSERVATION_MAX_AGE_S
from adapter import (EXECUTION_SECONDS, SKILL_HASH, SKILL_PATH, STANDARD, STOP_GRACE_SECONDS,
                     Measurement, assert_sha, load_module)

def isolation(outer_net, outer_pid):
    net, pid = (os.readlink("/proc/self/ns/"+kind) for kind in ("net","pid"))
    if net == outer_net or pid == outer_pid or not outer_net.startswith("net:[") or not outer_pid.startswith("pid:["):
        raise RuntimeError("ISOLATION_NAMESPACE_MISMATCH")
    env = tuple(os.environ.get(k) for k in ("ROS_DOMAIN_ID","ROS_LOCALHOST_ONLY","RMW_IMPLEMENTATION"))
    if env != ("1","1","rmw_fastrtps_cpp"):
        raise RuntimeError("ISOLATION_PROFILE_MISMATCH")
    links = subprocess.check_output(["ip","-o","link","show"], text=True, timeout=2)
    if [l.split(": ",2)[1] for l in links.splitlines()] != ["lo"]:
        raise RuntimeError("ISOLATION_NOT_LOOPBACK_ONLY")
    for family in ("-4","-6"):
        if subprocess.check_output(["ip",family,"route","show"],text=True,timeout=2).strip():
            raise RuntimeError("ISOLATION_HAS_EXTERNAL_ROUTES")
    return net,pid

class FixedExecutor:
    def __init__(self, run, observations, admission, stopping, outer_net, outer_pid, audit):
        self.run,self.observations,self.admission,self.stopping=run,observations,admission,stopping
        self.outer_net,self.outer_pid,self.audit=outer_net,outer_pid,audit
        self.summary=load_module("act01_fixed_summary",Path(__file__).with_name("simulation_result.py"))

    @staticmethod
    def stop_owned(proc):
        try:
            os.killpg(proc.pid,signal.SIGINT)
            proc.wait(STOP_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL)
            proc.wait(2)
        except ProcessLookupError:
            proc.wait(2)

    def __call__(self, received_ns):
        deadline=received_ns/1e9+EXECUTION_SECONDS
        assert_sha(SKILL_PATH,SKILL_HASH)
        isolation(self.outer_net,self.outer_pid)
        reason=self.admission.reject()
        if reason or self.stopping.is_set() or time.monotonic()>=deadline:
            return Measurement("not_dispatched",failure=reason or "DEADLINE_OR_STOP")
        frozen=self.run/"evaluation"
        frozen.mkdir()
        start=time.monotonic()
        with (frozen/"walking_test.log").open("x",encoding="utf-8") as log:
            proc=subprocess.Popen(["/usr/bin/python3","-u",str(SKILL_PATH)],stdout=log,stderr=subprocess.STDOUT,
                                  start_new_session=True, cwd=self.run)
            failure=None
            try:
                self.audit("dispatch",event="fixed_child_started",pid=proc.pid,argv=proc.args)
                while proc.poll() is None:
                    if time.monotonic()>=deadline:
                        failure="EXECUTION_TIMEOUT"
                    elif self.stopping.is_set():
                        failure="SUPERVISOR_STOP"
                    else:
                        failure=self.admission.reject(moving=True)
                    if failure:
                        self.stop_owned(proc)
                        break
                    time.sleep(.04)
            finally:
                if proc.poll() is None:
                    self.stop_owned(proc)
        distance_only_exit=self.summary.tolerance_compatible_exit(
            (frozen/"walking_test.log").read_text(),proc.returncode)
        if failure is None and (proc.returncode==0 or distance_only_exit):
            settle_until=time.monotonic()+1.3
            while time.monotonic()<min(deadline,settle_until):
                failure="SUPERVISOR_STOP" if self.stopping.is_set() else self.admission.reject(moving=True)
                if failure:
                    break
                time.sleep(.04)
            if failure is None and time.monotonic()>=deadline:
                failure="TERMINAL_OBSERVATION_DEADLINE"
        try:
            controller_snapshot=(self.observations/"controller.log").read_bytes()
            cutoff=time.monotonic()
            elapsed=cutoff-start
            self.freeze_window(frozen,start,cutoff,controller_snapshot)
            m=self.summary.summarize(frozen,proc.returncode)
        except (OSError,ValueError,KeyError,TypeError):
            return Measurement("measured",time.monotonic()-start,failure or "OBSERVATION_MISSING",proc.returncode)
        last=m["final_trace_pose"]
        pose=(dict(x_m=last["x"],y_m=last["y"],yaw_rad=math.radians(last["yaw_deg"]))
              if last and all(math.isfinite(v) for v in last.values()) else None)
        def number(key):
            x=m[key]
            return x if isinstance(x,(float,int)) and math.isfinite(x) else None
        terminal_fresh=(failure is None and self.terminal_recent(frozen,cutoff)
                        and number("last_second_state_gap_s") is not None
                        and 0 <= m["last_second_state_gap_s"] <= .6)
        stopped=(m["gate_results"].get("ENV-07") is True and terminal_fresh)
        if not failure and not m["gate_results"].get("ENV-06",False):
            failure=m["final_failure_reason"] or "ENV_06_UNCONFIRMED"
        result=Measurement("measured",elapsed,failure,proc.returncode,number("distance_x_m"),number("max_y_m"),
                           number("forward_seconds"),number("stop_max_horizontal_speed_m_s"),
                           m["physical_stand_observed"],terminal_fresh,pose,True if stopped else None,distance_only_exit)
        self.audit("dispatch",event="measurement_window",start_mono_s=start,cutoff_mono_s=cutoff,
                   timeout_deadline_mono_s=deadline,measurement=asdict(result))
        return result

    def freeze_window(self, frozen,start,cutoff,controller_snapshot):
        source=self.observations/"motion_trace.csv"
        with source.open(encoding="utf-8") as stream:
            lines=stream.read().splitlines(keepends=True)
        if not lines:
            raise ValueError("empty trace")
        rows=csv.DictReader(l for l in lines if l.endswith("\n"))
        with (frozen/"motion_trace.csv").open("x",encoding="utf-8",newline="") as file:
            writer=csv.DictWriter(file,fieldnames=rows.fieldnames)
            writer.writeheader()
            for row in rows:
                if start <= float(row["time_monotonic"]) <= cutoff:
                    writer.writerow(row)
        (frozen/"controller.log").write_bytes(controller_snapshot)

    @staticmethod
    def terminal_recent(frozen,cutoff):
        with (frozen/"motion_trace.csv").open(encoding="utf-8") as f:
            stamps=[float(x["time_monotonic"]) for x in csv.DictReader(f) if x["event"]=="STATE"]
        return bool(stamps) and 0 <= cutoff-stamps[-1] <= OBSERVATION_MAX_AGE_S
