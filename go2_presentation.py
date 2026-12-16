#!/usr/bin/env python3
"""Go2の状態とデモの進行を、ローカルブラウザに表示する。"""

import argparse
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import shlex
import socket
import sys
from tempfile import TemporaryDirectory
import threading
import time

from make_code.camera import go2_camera


ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "make_code" / "presentation.html"
DEMO_IMAGE = ROOT / "docs" / "environment_audit" / "mujoco_render.png"
MOTION_TOPICS = ("rt/sportmodestate", "rt/lf/sportmodestate")
MOTION_MAX_AGE = 0.5
UWB_MAX_AGE = 0.8
SEPARATION_LABELS = {
    "near": "離れていない", "pending": "離隔判定中", "far": "離れた",
    "stale": "受信待ち", "invalid": "測定値が無効",
}


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Dashboard:
    def __init__(self, demo=False):
        self.demo = demo
        self.session_id = None
        self.lock = threading.Lock()
        self.events = deque(maxlen=10)
        self.motion_sources = {}
        self.motion = {"label": "受信待ち", "code": None}
        self.uwb = None
        self.voice = {}
        self.speech = None
        self.services = {}

    def event(self, message):
        self.events.appendleft({"time": timestamp(), "message": message})

    def receive_motion(self, topic, sample):
        speed = math.hypot(*sample.velocity[:2])
        yaw = abs(sample.yaw_speed)
        if not math.isfinite(speed) or not math.isfinite(yaw):
            label = "運動状態が無効"
        elif speed > 0.03 and yaw > 0.05:
            label = "移動・旋回中"
        elif speed > 0.03:
            label = "移動中"
        elif yaw > 0.05:
            label = "旋回中"
        else:
            label = "静止・低速"
        with self.lock:
            self.motion_sources[topic] = (time.monotonic(), label, sample.error_code)

    def refresh_motion(self):
        if self.demo:
            return
        with self.lock:
            now = time.monotonic()
            fresh = next((item for topic in MOTION_TOPICS
                          if (item := self.motion_sources.get(topic)) and now - item[0] <= MOTION_MAX_AGE), None)
            label, code = fresh[1:] if fresh else (
                "運動状態の更新停止" if self.motion_sources else "受信待ち", None)
            if label != self.motion["label"]:
                self.event(f"現在動作：{label}")
            self.motion = {"label": label, "code": code}

    def receive_event(self, data):
        with self.lock:
            kind = data["kind"]
            if kind == "transcript":
                text = data["text"] or "音声を認識できませんでした"
                self.voice = {"text": text, "source": data["source"], "intent": None, "functions": []}
                self.event(f'{data["source"]}：{text}')
            elif kind == "intent" and self.voice:
                self.voice.update(intent=data["label"], dry_run=data["dry_run"])
                self.event(f'指示を解釈：{data["label"]}')
            elif kind in ("sdk", "function", "command") and self.voice:
                name = data.get("function") or data.get("command")
                if not isinstance(name, str):
                    raise ValueError("呼び出し情報が不正です。")
                functions = self.voice["functions"]
                if not functions or functions[-1] != name:
                    functions.append(name)
                    self.event(f"処理・指令：{name}")
            elif kind == "uwb":
                status = data["separation"]
                distance = data["distance"]
                if distance is not None and (type(distance) not in (int,float) or not math.isfinite(distance) or distance <= 0):
                    status, distance = 'invalid', None
                label = SEPARATION_LABELS[status]
                if self.uwb is None or status != self.uwb["status"]:
                    self.event(f"リモコンとの離隔：{label}")
                self.uwb = {"distance": distance, "label": label, "status": status,
                            "received": time.monotonic()}
            elif kind == "speech":
                self.speech = {"text": data["text"], "target": data["target"], "time": timestamp()}
                self.event(f'音声送信完了（{data["target"]}）：{data["text"]}')
            elif kind == "service":
                self.services[data['name']] = {'label':data['label'], 'detail':data.get('detail',''), 'received':time.monotonic()}
            elif kind == "event":
                self.event(data["message"])

    def refresh_uwb(self):
        if self.demo:
            return
        with self.lock:
            if self.uwb and time.monotonic() - self.uwb["received"] > UWB_MAX_AGE:
                self.uwb = None
                self.event("リモコンとの距離・離隔判定の更新停止")

    def snapshot(self, frames):
        with frames.condition:
            camera_ready = self.demo or (frames.jpeg is not None and frames.error is None
                                         and time.monotonic() - frames.last_received < 3)
            camera = {"ready": camera_ready, "error": frames.error}
        with self.lock:
            uwb = self.uwb or {"distance": None, "label": "受信待ち"}
            voice = {**self.voice, "functions": list(self.voice.get("functions", []))}
            motion_fresh = any(time.monotonic()-item[0] <= MOTION_MAX_AGE for item in self.motion_sources.values())
            services = {name: {**item, 'label':item['label'] if time.monotonic()-item['received'] < 2 else '更新停止'}
                        for name,item in self.services.items()}
            return {"demo": self.demo, "session_id": self.session_id, "robot_connected": not self.demo and (camera_ready or motion_fresh), "services":services, "motion": self.motion, "camera": camera,
                    "uwb": {"distance": uwb["distance"], "label": uwb["label"]},
                    "voice": voice, "speech": self.speech, "events": list(self.events)}


def fill_demo(dashboard):
    dashboard.motion = {"label": "デモ表示", "code": None}
    dashboard.receive_event({"kind":"event", "message":"デモを開始しました。実機への接続・音声送信は行いません。"})


def receive_events(channel, dashboard, stop):
    while not stop.is_set():
        try:
            payload = channel.recv(8192)
            dashboard.receive_event(json.loads(payload))
        except (TimeoutError, UnicodeError, ValueError, KeyError, TypeError):
            pass
        dashboard.refresh_motion()
        dashboard.refresh_uwb()


def start_live(dashboard, frames, stop, subscribers, net_if):
    interface = go2_camera.network_interface(net_if if net_if is not None else go2_camera.configured_interface())
    client = go2_camera.create_client(interface)
    from unitree_sdk2py.core.channel import ChannelSubscriber
    from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_

    for topic in MOTION_TOPICS:
        subscriber = ChannelSubscriber(topic, SportModeState_)
        subscriber.Init(lambda sample, topic=topic: dashboard.receive_motion(topic, sample), 1)
        subscribers.append(subscriber)
    worker = threading.Thread(target=go2_camera.capture, args=(frames, client, stop), daemon=True)
    worker.start()
    return worker


def make_handler(dashboard, frames, page, demo_image):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                self.send_error(403)
            elif self.path == "/":
                self.send_body(page, "text/html; charset=utf-8")
            elif self.path == "/state":
                body = json.dumps(dashboard.snapshot(frames), ensure_ascii=False).encode("utf-8")
                self.send_body(body, "application/json; charset=utf-8")
            elif self.path == "/camera":
                if demo_image is not None:
                    self.send_body(demo_image, "image/svg+xml" if demo_image.startswith(b"<svg") else "image/png")
                    return
                with frames.condition:
                    jpeg = frames.jpeg if frames.error is None and time.monotonic() - frames.last_received < 3 else None
                if jpeg is None:
                    self.send_error(503)
                else:
                    self.send_body(jpeg, "image/jpeg")
            else:
                self.send_error(404)

        def send_body(self, body, content_type):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, fmt, *args):
            pass

    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-socket", type=Path, help="MCPアプリから受け取るイベントソケット")
    parser.add_argument("--net-if", help="Go2接続用NIC名")
    parser.add_argument("--port", type=int, default=8765, help="ブラウザ用ポート（既定 8765）")
    parser.add_argument("--demo", action="store_true", help="実機を使わずに表示サンプルを開く")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port は1〜65535で指定してください。")

    dashboard = Dashboard(args.demo)
    dashboard.session_id = str(args.event_socket) if args.event_socket else None
    frames = go2_camera.Frames()
    stop = threading.Event()
    subscribers = []
    camera_worker = None
    event_worker = None
    try:
        with TemporaryDirectory(prefix="go2-presentation-", dir="/tmp") as directory, \
                socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as channel:
            address = str(args.event_socket or Path(directory) / "events.sock")
            channel.bind(address)
            channel.settimeout(0.15)
            if args.demo:
                fill_demo(dashboard)
            demo_image = (DEMO_IMAGE.read_bytes() if DEMO_IMAGE.exists() else
                          b'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><rect width="100%" height="100%" fill="#102a33"/><text x="240" y="225" fill="#92e7c9" font-size="32">DEMO CAMERA</text></svg>') if args.demo else None
            handler = make_handler(dashboard, frames, PAGE.read_bytes(), demo_image)
            with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
                try:
                    if not args.demo:
                        try:
                            camera_worker = start_live(dashboard, frames, stop, subscribers, args.net_if)
                        except (OSError, RuntimeError, ValueError, ImportError) as exc:
                            frames.set_error(exc)
                            dashboard.receive_event({'kind':'event','message':f'Go2接続待ち：{exc}'})
                    event_worker = threading.Thread(target=receive_events,
                                                    args=(channel, dashboard, stop), daemon=True)
                    event_worker.start()
                    print(f"ブラウザで開く → http://127.0.0.1:{args.port}/", flush=True)
                    print(f"別端末で実行 → export GO2_PRESENTATION_SOCKET={shlex.quote(address)}", flush=True)
                    server.serve_forever(poll_interval=0.25)
                finally:
                    stop.set()
                    if event_worker is not None:
                        event_worker.join()
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"GUIの起動に失敗しました。{exc}", file=sys.stderr)
        return 1
    finally:
        if camera_worker is not None:
            camera_worker.join(timeout=4)
        for subscriber in subscribers:
            subscriber.Close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
