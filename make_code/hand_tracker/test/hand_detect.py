#!/usr/bin/env python3
"""Display hand gesture recognition on the Go2 EDU camera feed."""

import argparse
import ipaddress
import json
import os
import subprocess
import sys
import time

import cv2
import mediapipe as mp
import numpy as np
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.go2.video.video_client import VideoClient

if __package__:
    from .settings import add_config_argument, parse_settings
else:
    from settings import add_config_argument, parse_settings


PALM_LANDMARKS = (0, 5, 9, 13, 17)
WINDOW = 'Go2 Hand Detection'


def find_go2_interface():
    result = subprocess.run(['ip', '-j', '-4', 'addr', 'show'], capture_output=True,
                            text=True, check=True)
    subnet = ipaddress.ip_network('192.168.123.0/24')
    matches = [interface['ifname'] for interface in json.loads(result.stdout) if any(
        ipaddress.ip_address(address['local']) in subnet
        for address in interface.get('addr_info', []) if address['family'] == 'inet'
    )]
    if len(matches) != 1:
        raise RuntimeError('Go2側のNICを特定できません。--net-if で指定してください。')
    return matches[0]


def resolve_go2_interface(explicit, configured):
    return explicit or os.environ.get('GO2_NET_IF', '').strip() or configured or find_go2_interface()


def read_frame(client):
    code, data = client.GetImageSample()
    if code != 0:
        raise RuntimeError(f'カメラ取得に失敗しました（応答コード: {code}）。')
    if data is None or len(data) == 0:
        raise RuntimeError('カメラから空の画像が返されました。')
    frame = cv2.imdecode(np.frombuffer(bytes(data), dtype=np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise RuntimeError('カメラ画像を復号できません。')
    return frame


def draw_result(frame, result):
    height, width = frame.shape[:2]
    labels = []
    for index, landmarks in enumerate(result.hand_landmarks):
        color = ((40, 220, 255), (100, 255, 90))[index]
        for point in landmarks:
            cv2.circle(frame, (round(point.x * width), round(point.y * height)),
                       3, color, -1, cv2.LINE_AA)

        center_x = sum(landmarks[i].x for i in PALM_LANDMARKS) / len(PALM_LANDMARKS)
        center_y = sum(landmarks[i].y for i in PALM_LANDMARKS) / len(PALM_LANDMARKS)
        cv2.drawMarker(frame, (round(center_x * width), round(center_y * height)),
                       color, cv2.MARKER_CROSS, 20, 2, cv2.LINE_AA)
        gestures = result.gestures[index] if index < len(result.gestures) else []
        gesture = f'{gestures[0].category_name} {gestures[0].score:.2f}' if gestures else 'Unclassified'
        labels.append((f'{gesture}  center=({center_x:.3f}, {center_y:.3f})', color))

    if not labels:
        labels.append(('No hand detected', (255, 255, 255)))
    for row, (label, color) in enumerate(labels):
        origin = (10, 24 + row * 24)
        cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    color, 1, cv2.LINE_AA)


def main():
    parser = argparse.ArgumentParser(description='Go2のカメラ映像に手の認識結果を表示します。')
    parser.add_argument('--net-if', help='Go2側のネットワークインターフェース')
    add_config_argument(parser)
    args = parser.parse_args()
    settings = parse_settings(parser, args.config)

    options = mp.tasks.vision.GestureRecognizerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(settings.model_path)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
    )
    try:
        net_if = resolve_go2_interface(args.net_if, settings.net_if)
        ChannelFactoryInitialize(0, net_if)
        client = VideoClient()
        client.SetTimeout(3.0)
        client.Init()

        with mp.tasks.vision.GestureRecognizer.create_from_options(options) as recognizer:
            cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
            try:
                last_timestamp_ms = -1
                while True:
                    frame = read_frame(client)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                    timestamp_ms = max(time.monotonic_ns() // 1_000_000, last_timestamp_ms + 1)
                    result = recognizer.recognize_for_video(image, timestamp_ms)
                    last_timestamp_ms = timestamp_ms
                    draw_result(frame, result)
                    cv2.imshow(WINDOW, frame)
                    if (cv2.waitKey(1) & 0xFF) in (ord('q'), 27):
                        break
            finally:
                cv2.destroyAllWindows()
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, cv2.error) as exc:
        print(f'エラー: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
