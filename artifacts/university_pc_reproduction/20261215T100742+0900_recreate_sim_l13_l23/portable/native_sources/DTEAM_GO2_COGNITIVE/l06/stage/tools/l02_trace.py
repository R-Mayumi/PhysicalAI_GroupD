import csv
import math
import sys
import time

import rclpy
from control_msgs.msg import DynamicJointState
from control_input_msgs.msg import Inputs

if len(sys.argv) != 3:
    raise SystemExit(
        "Usage: r9_d11_trace.py OUTPUT.csv DURATION_SEC"
    )

output = sys.argv[1]
duration = float(sys.argv[2])

if not math.isfinite(duration) or not 0 < duration <= 600:
    raise SystemExit("Invalid duration")

rclpy.init()
node = rclpy.create_node("r9_d11_trace")

fields = [
    "time_monotonic", "event",
    "x", "y", "z",
    "vx", "vy", "vz",
    "roll_deg", "pitch_deg", "yaw_deg",
    "command", "lx", "ly", "rx", "ry"
]

count = 0
input_count = 0

def rpy_from_quaternion(imu):
    q = [
        float(imu["orientation." + k])
        for k in ("w", "x", "y", "z")
    ]
    norm = math.sqrt(sum(v*v for v in q))

    if not math.isfinite(norm) or norm < 0.5:
        raise ValueError("Invalid quaternion")

    w, x, y, z = [v/norm for v in q]

    roll = math.atan2(
        2*(w*x+y*z),
        1-2*(x*x+y*y)
    )
    pitch = math.asin(max(-1.0, min(
        1.0, 2*(w*y-z*x)
    )))
    yaw = math.atan2(
        2*(w*z+x*y),
        1-2*(y*y+z*z)
    )

    return [
        math.degrees(v)
        for v in (roll, pitch, yaw)
    ]

with open(output, "x", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(fields)

    def on_state(msg):
        global count
        try:
            sensors = {
                name: dict(zip(
                    item.interface_names, item.values
                ))
                for name, item in zip(
                    msg.joint_names,
                    msg.interface_values
                )
                if name in ("odometer", "imu_sensor")
            }

            odom = sensors["odometer"]
            imu = sensors["imu_sensor"]

            xyz = [
                float(odom["position." + k])
                for k in "xyz"
            ]
            velocity = [
                float(odom["velocity." + k])
                for k in "xyz"
            ]
            rpy = rpy_from_quaternion(imu)

            if not all(
                math.isfinite(v)
                for v in xyz + velocity + rpy
            ):
                return

            writer.writerow([
                time.monotonic(), "STATE",
                *xyz, *velocity, *rpy,
                "", "", "", "", ""
            ])
            count += 1

        except (KeyError, ValueError, TypeError, IndexError):
            pass

    def on_input(msg):
        global input_count
        writer.writerow([
            time.monotonic(), "INPUT",
            "", "", "", "", "", "",
            "", "", "",
            msg.command, msg.lx, msg.ly, msg.rx, msg.ry
        ])
        input_count += 1

    state_sub = node.create_subscription(
        DynamicJointState,
        "/dynamic_joint_states",
        on_state,
        50
    )
    input_sub = node.create_subscription(
        Inputs,
        "/control_input",
        on_input,
        20
    )

    print("R9-D11 RECORDER READY", flush=True)

    try:
        end = time.monotonic() + duration
        while time.monotonic() < end:
            rclpy.spin_once(
                node, timeout_sec=0.1
            )
    finally:
        f.flush()
        node.destroy_node()
        rclpy.shutdown()

print("STATE_COUNT =", count)
print("INPUT_COUNT =", input_count)
print("OUTPUT =", output)

if count < 100:
    raise SystemExit(
        "R9-D11 FAIL: insufficient telemetry"
    )

print("R9-D11 RECORD PASS")
