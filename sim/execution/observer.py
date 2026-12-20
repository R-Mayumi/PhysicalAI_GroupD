"""Receive state inside the existing Simulator's isolated DDS network."""
from datetime import datetime, timezone
import json
import math
import re
from pathlib import Path
import sys
import time
from uuid import uuid4

import rclpy
from control_msgs.msg import DynamicJointState
from controller_manager_msgs.srv import ListControllers

MAILBOX = Path(sys.argv[1])
SOURCE = "/dynamic_joint_states (control_msgs/msg/DynamicJointState)"
from g05_config import OBSERVATION_MAX_AGE_NS as TTL_NS
BOOT_ID = Path("/proc/sys/kernel/random/boot_id").read_text().strip()

def active_session():
    return MAILBOX if not (MAILBOX / "stop.request").exists() else None

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def values(msg):
    if len(msg.joint_names) != len(msg.interface_values) or len(set(msg.joint_names)) != len(msg.joint_names):
        raise ValueError("joint layout")
    data = {}
    for n, row in zip(msg.joint_names, msg.interface_values):
        if len(row.interface_names) != len(row.values) or len(set(row.interface_names)) != len(row.interface_names):
            raise ValueError("interface layout")
        data[n] = {k: v if math.isfinite(v) else None for k, v in zip(row.interface_names, row.values)}
    odom, imu = data["odometer"], data["imu_sensor"]
    data = {n: v for n, v in data.items() if re.search(r"(hip|thigh|calf)_joint$", n)}
    position = {k: odom["position." + k] for k in "xyz"}
    velocity = {k: odom["velocity." + k] for k in "xyz"}
    quat = [imu["orientation." + k] for k in "wxyz"]
    if any(v is None for v in [*position.values(), *velocity.values(), *quat]) or len(data) != 12:
        raise ValueError("incomplete measurements")
    norm = math.hypot(*quat)
    if norm < .5:
        raise ValueError("quaternion")
    w, x, y, z = (q / norm for q in quat)
    return dict(position_m=position, velocity_mps=velocity, orientation_deg=dict(
        roll=math.degrees(math.atan2(2*(w*x+y*z), 1-2*(x*x+y*y))),
        pitch=math.degrees(math.asin(max(-1., min(1., 2*(w*y-z*x))))),
        yaw=math.degrees(math.atan2(2*(w*z+x*y), 1-2*(y*y+z*z)))),
        joints={n: dict(position_rad=v.get("position"), velocity_rad_s=v.get("velocity"),
                        effort_nm=v.get("effort")) for n,v in data.items()})

def main():
    session_dir=Path(sys.argv[1])
    rclpy.init()
    node=rclpy.create_node("b02_read_only")
    client=node.create_client(ListControllers,"/controller_manager/list_controllers")
    pending=controllers=None
    last_sample=last_query=0
    def observe(msg):
        nonlocal last_sample
        mono=time.monotonic_ns()
        if mono-last_sample < 100_000_000:
            return
        last_sample=mono
        timestamp=utc()
        try:
            robot=values(msg)
        except (ValueError, KeyError, TypeError):
            robot=None
        if active_session()!=session_dir:
            return
        row=dict(session_id=session_dir.name,sample_id=uuid4().hex,
                 observed_at_utc=timestamp,source=SOURCE,monotonic_ns=mono,boot_id=BOOT_ID,
                 robot=robot,controllers=controllers, freshness_limit_s=TTL_NS/1e9,
                 netns=str(Path("/proc/self/ns/net").readlink()),
                 validity="valid" if robot is not None else "invalid_state")
        temp=MAILBOX / "snapshot.tmp"
        temp.write_text(json.dumps(row,allow_nan=False))
        temp.replace(MAILBOX / "snapshot.json")
        with (MAILBOX / "observer.jsonl").open("a") as log:
            log.write(json.dumps(row,allow_nan=False) + "\n")
    node.create_subscription(DynamicJointState,"/dynamic_joint_states",observe,10)
    try:
        while rclpy.ok() and active_session()==session_dir:
            rclpy.spin_once(node,timeout_sec=.05)
            now=time.monotonic_ns()
            if pending is not None and pending.done():
                response=pending.result()
                controllers=None if response is None else dict(monotonic_ns=now,states={c.name:c.state for c in response.controller})
                pending=None
            if now-last_query>=250_000_000 and pending is None and client.service_is_ready():
                pending=client.call_async(ListControllers.Request())
                last_query=now
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

if __name__=="__main__":
    main()
