"""Exercise the proposed transport locally, and validate payloads offline."""
import hashlib
import json
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import time

topics = {
    "detection": "DetectionResult",
    "robot_state": "RobotState",
    "world_state": "WorldState",
    "action_request": "ActionRequest",
    "action_result": "ActionResult",
}

def digest(payload):
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def fixtures():
    base = dict(schema_version="1.0", timestamp_ns=time.time_ns(), clock="system", frame_id="map")
    detection = dict(base, source="S07-R2-fixture", label="試験物", confidence=.9,
                     valid=True, bbox_px=None, position_m=dict(x=1, y=0, z=0))
    robot = dict(base, pose=dict(x_m=0, y_m=0, yaw_rad=0), velocity=None,
                 mode="mock", error_code=None, valid=True)
    return {
        "detection": detection,
        "robot_state": robot,
        "world_state": dict(base, robot_state=robot, objects=[detection], obstacles=[], valid=True),
        "action_request": dict(base, request_id="S07-R2-mock", profile="mock", timeout_s=1,
                               action="stand", target={}),
        "action_result": dict(base, request_id="S07-R2-mock", profile="mock", status="NOT_SUPPORTED",
                              reason="mock payload only", elapsed_s=0, measured_pose=None,
                              distance_m=None, stop_confirmed=None),
    }

def transport(mode, out):
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from std_msgs.msg import String

    assert [name for _, name in socket.if_nameindex()] == ["lo"]
    qos = QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=10,
                     reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.VOLATILE)
    rclpy.init()
    node = rclpy.create_node("s07_r2_contract_" + mode)
    try:
        names = {key: "/groupd/" + key for key in topics}
        if mode == "sub":
            received = {key: [] for key in topics}
            subscriptions = []
            reception = {key: [] for key in topics}
            def receive(key):
                def callback(msg):
                    reception[key].append(time.time_ns())
                    received[key].append({"data": msg.data, "sha256": digest(msg.data)})
                return callback
            for key, name in names.items():
                subscriptions.append(node.create_subscription(String, name, receive(key), qos))
            deadline = time.monotonic() + 15
            while not all(len(items) >= 2 for items in received.values()) and time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=.1)
            info = {}
            for key, name in names.items():
                peers = node.get_publishers_info_by_topic(name)
                info[key] = [{"name": p.node_name, "type": p.topic_type,
                              "configured_pub_depth": qos.depth,
                              "discovered_pub_depth": p.qos_profile.depth,
                              "reliability": p.qos_profile.reliability.name,
                              "durability": p.qos_profile.durability.name,
                              "discovered_history": p.qos_profile.history.name}
                             for p in peers]
            (out / "received.json").write_text(json.dumps(received, ensure_ascii=False, indent=2))
            (out / "active_sockets.log").write_text(subprocess.check_output(["ss", "-uapn"], text=True))
            (out / "receiver_clock_ns.json").write_text(json.dumps(reception, indent=2))
            (out / "publisher_graph.json").write_text(json.dumps(info, indent=2))
            assert all(len(items) == 2 for items in received.values()), received
        else:
            pubs = {key: node.create_publisher(String, name, qos) for key, name in names.items()}
            deadline = time.monotonic() + 10
            while not all(pub.get_subscription_count() == 1 for pub in pubs.values()):
                assert time.monotonic() < deadline, "discovery timeout"
                rclpy.spin_once(node, timeout_sec=.1)
            data = {}
            for key, normal in fixtures().items():
                invalid = dict(normal)
                invalid.pop("timestamp_ns")
                pairs = [json.dumps(obj, ensure_ascii=False, separators=(",", ":")) for obj in (normal, invalid)]
                data[key] = [{"data": payload, "sha256": digest(payload)} for payload in pairs]
                for payload in pairs:
                    pubs[key].publish(String(data=payload))
            (out / "sent.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
            # Retain publisher graph while the receiver records its peers.
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline and not (out / "publisher_graph.json").exists():
                rclpy.spin_once(node, timeout_sec=.1)
    finally:
        node.destroy_node()
        rclpy.shutdown()

def validate(out, schema_path, test_path):
    from jsonschema import Draft202012Validator
    schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
    Draft202012Validator.check_schema(schema)
    sent = json.loads((out / "sent.json").read_text())
    received = json.loads((out / "received.json").read_text())
    graph = json.loads((out / "publisher_graph.json").read_text())
    check = runpy.run_path(str(test_path))["check"]
    reception = json.loads((out / "receiver_clock_ns.json").read_text())
    print("schema_sha256", hashlib.sha256(schema_path.read_bytes()).hexdigest())
    for key, definition in topics.items():
        assert sent[key] == received[key]
        peer, = graph[key]
        assert (peer["type"], peer["name"], peer["reliability"], peer["durability"]) == (
            "std_msgs/msg/String", "s07_r2_contract_pub", "RELIABLE", "VOLATILE")
        validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": f"#/$defs/{definition}"})
        normal_errors, invalid_errors = [
            [err.message for err in validator.iter_errors(json.loads(item["data"]))]
            for item in received[key]]
        assert not normal_errors and invalid_errors
        valid_json, bad_json = [json.loads(item["data"]) for item in received[key]]
        assert check(definition, valid_json, reception[key][0]) is True
        rejected = False
        try:
            check(definition, bad_json, reception[key][1])
        except (ValueError, __import__("jsonschema").exceptions.ValidationError):
            rejected = True
        assert rejected, key
        print(f"receive age ns (valid): {reception[key][0] - valid_json['timestamp_ns']}")
        print(f"/groupd/{key}: 2/2 byte-identical UTF-8; valid accepted; invalid rejected: {invalid_errors}")

mode, output, *args = sys.argv[1:]
if mode == "check":
    validate(Path(output), Path(args[0]), Path(args[1]))
else:
    transport(mode, Path(output))
