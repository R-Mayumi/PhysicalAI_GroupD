"""Generic two-process ROS dependency probe; not the D-team contract tests."""
import json
import sys
import time
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.utilities import get_rmw_implementation_identifier
from std_msgs.msg import String

assert get_rmw_implementation_identifier() == 'rmw_fastrtps_cpp'
role = sys.argv[1]
qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                 durability=DurabilityPolicy.VOLATILE, history=HistoryPolicy.KEEP_LAST)
expected = [json.dumps({'probe': 'environment_only', 'index': i}, separators=(',', ':')) for i in range(3)]
rclpy.init(args=[])
node = rclpy.create_node('university_environment_' + role)
received = []
try:
    if role == 'subscriber':
        subscription = node.create_subscription(String, '/university_reproduction/diagnostic',
                                                lambda msg: received.append(msg.data), qos)
        deadline = time.monotonic() + 12
        while len(received) < 3 and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        assert received == expected, received
        print(json.dumps({'status': 'PASS', 'role': role, 'received': received,
                          'rmw': get_rmw_implementation_identifier(), 'formal_acceptance': False}))
    else:
        publisher = node.create_publisher(String, '/university_reproduction/diagnostic', qos)
        deadline = time.monotonic() + 8
        while publisher.get_subscription_count() < 1 and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        assert publisher.get_subscription_count() >= 1, 'Discovery timed out'
        for payload in expected:
            publisher.publish(String(data=payload))
            rclpy.spin_once(node, timeout_sec=0.15)
        print(json.dumps({'status': 'PASS', 'role': role, 'sent': expected, 'formal_acceptance': False}))
finally:
    node.destroy_node()
    rclpy.shutdown()
