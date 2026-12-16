"""One MuJoCo session, sensor and renderer share one MjData. No actuator calls."""
import math
from pathlib import Path
import struct
import sys
import time
import xml.etree.ElementTree as ET
import zlib

import mujoco
import numpy as np

from common import ANGLES, FRAME, MAX_RANGE, ORIGIN, SOURCE, append, read, write

root, out = map(Path, sys.argv[1:])
scene = root / "scene"
go2 = ET.parse(scene / "go2_l01.xml")
base = go2.find(".//body[@name='base_link']")
sensor = go2.find("sensor")
for index, yaw in enumerate(ANGLES):
    angle = math.radians(yaw)
    ET.SubElement(base, "site", name=f"scan_site_{index}", pos=" ".join(map(str, ORIGIN)),
                  zaxis=f"{math.cos(angle):.12g} {math.sin(angle):.12g} 0", size=".003", rgba="0 0 0 0")
    ET.SubElement(sensor, "rangefinder", name=f"scan_range_{index}", site=f"scan_site_{index}")
for kind in ("framepos", "framequat", "framelinvel", "frameangvel"):
    ET.SubElement(sensor, kind, name="scan_base_"+kind, objtype="xbody", objname="base_link")
go2.write(scene / "scan_go2.xml", encoding="unicode")
world = ET.parse(scene / "l01.xml")
world.find("include").set("file", "scan_go2.xml")
world.write(scene / "scan_scene.xml", encoding="unicode")

model = mujoco.MjModel.from_xml_path(str(scene / "scan_scene.xml"))
data = mujoco.MjData(model)
mujoco.mj_resetDataKeyframe(model, data, model.key("home").id)
data.ctrl[:] = 0.0
body = model.body("l01_box").mocapid[0]
geom_id = model.geom("l01_obstacle").id
sensor_ids = [model.sensor(f"scan_range_{i}").adr[0] for i in range(len(ANGLES))]
sites = [model.site(f"scan_site_{i}").id for i in range(len(ANGLES))]
positions = {"A": (.85, 2, .28), "B": (.85, 0., .28), "C": (.85, .55, .28), "D": (.85, .55, .28)}

def sensed():
    return [float(data.sensordata[index]) for index in sensor_ids]

def robot_observation():
    base_pos = data.sensor("scan_base_framepos").data
    matrix = np.zeros(9)
    mujoco.mju_quat2Mat(matrix, data.sensor("scan_base_framequat").data)
    r = matrix.reshape(3, 3)
    v = data.sensor("scan_base_framelinvel").data
    speed = data.sensor("scan_base_frameangvel").data
    return {
        "pose": dict(x_m=float(base_pos[0]), y_m=float(base_pos[1]), yaw_rad=math.atan2(r[1,0],r[0,0])),
        "z_m": float(base_pos[2]), "rotation": r.tolist(),
        "velocity": dict(vx_mps=float(v[0]), vy_mps=float(v[1]), yaw_rate_radps=float(speed[2])),
        "source": "same MuJoCo session: base framepos, framequat, framelinvel and frameangvel sensors",
    }

def png(path, pixels):
    y,x = pixels.shape[:2]
    def chunk(kind, payload):
        return struct.pack(">I", len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",x,y,8,2,0,0,0))+
                     chunk(b"IDAT",zlib.compress(b"".join(b"\0"+row.tobytes() for row in pixels)))+chunk(b"IEND",b""))

def picture(renderer, case, values):
    renderer.update_scene(data, camera="l01_camera")
    for index, raw in enumerate(values):
        start = data.site_xpos[sites[index]]
        direction = data.site_xmat[sites[index]].reshape(3,3)[:,2]
        hit = case != "D" and 0.02 <= raw <= MAX_RANGE
        extent = raw if hit else MAX_RANGE
        color = ([1.,.16,.05,1.] if hit else [.12,1.,.52,1.] if case!="D" else [.6,.6,.65,1.])
        geom = renderer.scene.geoms[renderer.scene.ngeom]
        mujoco.mjv_initGeom(geom, mujoco.mjtGeom.mjGEOM_LINE, np.zeros(3), np.zeros(3), np.eye(3).ravel(), color)
        mujoco.mjv_connector(geom,mujoco.mjtGeom.mjGEOM_LINE,4.0,start,start+extent*direction)
        renderer.scene.ngeom += 1
    png(out / f"mujoco_{case}.png",renderer.render())

with mujoco.Renderer(model, height=480, width=640) as renderer:
    write(out / "sim.ready", {"mujoco": mujoco.__version__, "session":out.name, "actuation":False})
    for revision, (case, pos) in enumerate(positions.items(),1):
        request = out / f"sample-{revision}.request"
        while not request.exists():
            if (out / "stop.request").exists(): raise SystemExit(130)
            time.sleep(.025)
        data.mocap_pos[body] = pos
        mujoco.mj_forward(model, data)
        picture(renderer, case, sensed())
        mujoco.mj_forward(model, data)
        rays = sensed()
        mono, stamp = time.monotonic_ns(), time.time_ns()
        frame = dict(session=out.name, revision=revision, timestamp_ns=stamp, clock="system",
                     mono_ns=mono, source=SOURCE, frame_id=FRAME, distance_unit="m",
                     yaw_angles_deg=ANGLES, raw_m=rays if case!="D" else [None]*len(rays),
                     injected_missing=case=="D", robot=robot_observation())
        # Evaluator-only geometry: this file is never opened by Publisher, Subscriber or Planner.
        append(out / "ground_truth.jsonl", dict(case=case, revision=revision, timestamp_ns=stamp,
               center_odom_m=data.geom_xpos[geom_id].tolist(), half_size_m=model.geom_size[geom_id].tolist(),
               site_origins_odom_m=[data.site_xpos[i].tolist() for i in sites],
               site_directions_odom=[data.site_xmat[i].reshape(3,3)[:,2].tolist() for i in sites],
               underlying_sensordata_m=rays))
        write(out / "sensor" / f"{revision}.json",frame)
    while not (out/"done").exists():
        if (out/"stop.request").exists(): raise SystemExit(130)
        time.sleep(.05)
