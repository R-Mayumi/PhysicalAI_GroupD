import json
import time
from pathlib import Path

SOURCE = "SCAN_01/mujoco_rangefinder"
FRAME = "base_link"
WORLD = "odom"
ANGLES = (-45, -30, -15, 0, 15, 30, 45)
ORIGIN = (0.285, 0.0, 0.12)
MAX_RANGE = 1.50
TTL_NS = 600_000_000

def write(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    tmp.replace(path)

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def append(path, obj):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(obj, ensure_ascii=False, allow_nan=False) + "\n")

def fresh(meta):
    return (0 <= time.monotonic_ns()-meta["mono_ns"] <= TTL_NS
            and 0 <= time.time_ns()-meta["timestamp_ns"] <= TTL_NS)

def header(timestamp_ns, frame):
    return dict(schema_version="1.0", timestamp_ns=timestamp_ns, clock="system", frame_id=frame)
