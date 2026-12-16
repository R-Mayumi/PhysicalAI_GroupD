"""Read-only discovery and state check before sending any motion input."""
import math
import re
import statistics
import sys
import time

import rclpy
from control_msgs.msg import DynamicJointState

rclpy.init()
node = rclpy.create_node("s05_state_preflight")
samples = []

def state(msg):
    items = dict(zip(msg.joint_names, msg.interface_values))
    joints = [name for name in items if re.search(r"(hip|thigh|calf)_joint$", name)]
    if len(joints) != 12 or not {"odometer", "imu_sensor"} <= items.keys():
        return
    if all(items[name].values and all(math.isfinite(x) for x in items[name].values)
           for name in [*joints, "odometer", "imu_sensor"]):
        samples.append(time.monotonic())

sub = node.create_subscription(DynamicJointState, "/dynamic_joint_states", state, 50)
try:
    deadline = time.monotonic() + 15
    pubs = readers = []
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=.15)
        pubs = node.get_publishers_info_by_topic("/dynamic_joint_states")
        readers = node.get_subscriptions_info_by_topic("/control_input")
        if pubs and readers and samples and samples[-1] - samples[0] >= 1.2:
            break
    assert pubs and readers and len(samples) >= 50 and samples[-1] - samples[0] >= 1.2, (len(pubs), len(readers), len(samples))
    assert any(ep.node_name == "unitree_guide_controller" for ep in readers)
    with open(sys.argv[1], "a") as f:
        for topic, role, endpoints in (("/dynamic_joint_states", "publisher", pubs), ("/control_input", "subscriber", readers)):
            for ep in endpoints:
                qos = ep.qos_profile
                print(topic, role, ep.topic_type, ep.node_name, qos.reliability.name,
                      qos.durability.name, qos.history.name, qos.depth, file=f)
        print(f"Observed {len(samples)} samples; { (len(samples)-1)/(samples[-1]-samples[0]):.1f} Hz", file=f)
    print("12 joints with finite state; odometer and IMU present")
finally:
    node.destroy_node()
    rclpy.shutdown()
