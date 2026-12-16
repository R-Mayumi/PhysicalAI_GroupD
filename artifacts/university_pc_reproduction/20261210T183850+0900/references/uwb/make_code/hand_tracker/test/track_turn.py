#!/usr/bin/env python3
"""Turn a Go2 EDU in place to center a single Pointing_Up hand."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import math
import subprocess
import sys
import threading
import time

import cv2
import mediapipe as mp
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.go2.sport.sport_client import SportClient
from unitree_sdk2py.go2.video.video_client import VideoClient
from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_

if __package__:
    from .hand_detect import PALM_LANDMARKS, draw_result, read_frame, resolve_go2_interface
    from .settings import add_config_argument, parse_settings
else:
    from hand_detect import PALM_LANDMARKS, draw_result, read_frame, resolve_go2_interface
    from settings import add_config_argument, parse_settings


WINDOW = 'Go2 Turn Tracking'


@dataclass(frozen=True)
class Hand:
    x: float
    y: float
    size: float
    side: str
    pointing: bool

    def is_near(self, previous):
        return (self.side == previous.side
                and math.hypot(self.x - previous.x, self.y - previous.y) <= 0.10)

    def matches(self, previous):
        return self.is_near(previous) and 0.65 <= self.size / previous.size <= 1.5


def detected_hands(result, min_gesture_score):
    hands = []
    for index, points in enumerate(result.hand_landmarks):
        if index >= len(result.handedness) or not result.handedness[index]:
            continue
        palm = [points[i] for i in PALM_LANDMARKS]
        x = sum(point.x for point in palm) / len(palm)
        y = sum(point.y for point in palm) / len(palm)
        size = math.hypot(points[0].x - points[9].x, points[0].y - points[9].y)
        if not (math.isfinite(size) and size > 0 and 0 <= x <= 1 and 0 <= y <= 1):
            continue
        gestures = result.gestures[index] if index < len(result.gestures) else []
        pointing = bool(gestures and gestures[0].category_name == 'Pointing_Up'
                        and gestures[0].score >= min_gesture_score)
        hands.append(Hand(x, y, size, result.handedness[index][0].category_name, pointing))
    return hands


def pointing_candidate(hands):
    candidates = [hand for hand in hands if hand.pointing]
    return candidates[0] if len(candidates) == 1 else None


class Tracker:
    def __init__(self, settings, *, keep_armed_on_loss=False):
        self.settings = settings
        self.keep_armed_on_loss = keep_armed_on_loss
        self.armed = False
        self.tracking = False
        self.previous = None
        self.first_seen = 0.0
        self.last_seen = 0.0

    def reset(self, armed=False):
        self.armed = armed
        self.tracking = False
        self.previous = None

    def update(self, hands, captured_at):
        if not self.armed:
            return 0.0
        candidate = pointing_candidate(hands)
        same_hand = (candidate is not None and self.previous is not None
                     and captured_at - self.last_seen <= self.settings.max_frame_age_seconds
                     and [hand for hand in hands if hand.matches(self.previous)] == [candidate])

        if self.tracking and not same_hand:
            self.reset(armed=self.keep_armed_on_loss)
            return 0.0
        if candidate is None:
            self.previous = None
            return 0.0
        if not same_hand:
            self.first_seen = captured_at
        self.previous = candidate
        self.last_seen = captured_at
        self.tracking = captured_at - self.first_seen >= self.settings.confirm_seconds
        error = candidate.x - 0.5
        if not self.tracking or abs(error) <= self.settings.yaw_deadband:
            return 0.0
        limit = self.settings.max_yaw_speed_rad_s
        return max(-limit, min(limit, -self.settings.yaw_gain * error))


class MotionDrive:
    """Send commands from one thread and expire them if the camera loop stalls."""

    def __init__(self, client, settings, *, expire_as_fault):
        self.client = client
        self.settings = settings
        self.expire_as_fault = expire_as_fault
        self.command = (0.0, 0.0, 0.0)
        self.robot_state = None
        self.fault = None
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.run)

    def receive_state(self, message):
        self.robot_state = (message.error_code, time.monotonic())

    def state_error(self, now):
        state = self.robot_state
        if state is None or now - state[1] > self.settings.max_state_age_seconds:
            return 'Go2の新しい運動状態を受信できません。'
        if state[0] != 0:
            return f'Go2の運動状態にエラーがあります（コード: {state[0]}）。'
        return None

    def stop(self):
        for _ in range(3):
            try:
                if self.client.StopMove() == 0:
                    return
            except Exception:
                pass
        self.fault = 'Go2の停止応答を確認できません。リモコンで停止してください。'
        print(self.fault, file=sys.stderr, flush=True)

    def run(self):
        moving = False
        try:
            while not self.done.is_set():
                forward, yaw, captured_at = self.command
                now = time.monotonic()
                if (forward or yaw) and now - captured_at > self.settings.max_frame_age_seconds:
                    if self.expire_as_fault:
                        self.fault = 'カメラ画像または認識結果の更新が途絶えました。'
                        return
                    forward = yaw = 0.0
                if forward or yaw:
                    self.fault = self.state_error(now)
                    if self.fault:
                        return
                    moving = True
                    code = self.client.Move(forward, 0.0, yaw)
                    if code != 0:
                        self.fault = f'移動指令の送信に失敗しました（コード: {code}）。'
                        return
                elif moving:
                    self.stop()
                    moving = False
                    if self.fault:
                        return
                self.done.wait(0.05)
        except Exception as exc:
            self.fault = f'移動制御エラー: {exc}'
        finally:
            if moving:
                self.stop()


def recognize_frame(camera, recognizer, last_timestamp_ms):
    captured_at = time.monotonic()
    frame = read_frame(camera)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    timestamp_ms = max(int(captured_at * 1000), last_timestamp_ms + 1)
    result = recognizer.recognize_for_video(image, timestamp_ms)
    return frame, result, captured_at, timestamp_ms


@contextmanager
def tracking_session(net_if, settings, *, with_motion=True, expire_as_fault=True):
    net_if = resolve_go2_interface(net_if, settings.net_if)
    ChannelFactoryInitialize(0, net_if)
    camera = VideoClient()
    camera.SetTimeout(0.25)
    camera.Init()
    options = mp.tasks.vision.GestureRecognizerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(settings.model_path)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
    )
    with mp.tasks.vision.GestureRecognizer.create_from_options(options) as recognizer:
        if not with_motion:
            yield camera, None, recognizer
            return

        sport = SportClient()
        sport.SetTimeout(0.25)
        sport.Init()
        drive = MotionDrive(sport, settings, expire_as_fault=expire_as_fault)
        state = ChannelSubscriber('rt/lf/sportmodestate', SportModeState_)
        try:
            state.Init(drive.receive_state, 1)
            drive.thread.start()
            try:
                yield camera, drive, recognizer
            finally:
                drive.done.set()
                drive.thread.join()
            if drive.fault:
                raise RuntimeError(drive.fault)
        finally:
            state.Close()


def track_camera(camera, drive, recognizer, settings):
    tracker = Tracker(settings)
    last_timestamp_ms = -1
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    try:
        while not drive.fault:
            frame, result, captured_at, last_timestamp_ms = recognize_frame(
                camera, recognizer, last_timestamp_ms)

            if time.monotonic() - captured_at > settings.max_frame_age_seconds:
                tracker.reset()
            yaw = tracker.update(detected_hands(result, settings.min_gesture_score), captured_at)
            if yaw == 0.0:
                drive.command = (0.0, 0.0, captured_at)

            draw_result(frame, result)
            status = 'Tracking' if tracker.tracking else 'Waiting for Pointing_Up'
            if not tracker.armed:
                status = 'Stopped (r: start)'
            cv2.putText(frame, f'{status} | yaw {yaw:+.2f} rad/s',
                        (10, frame.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == ord(' ') or (key == ord('r') and not tracker.armed):
                tracker.reset(armed=key == ord('r'))
                yaw = 0.0
            drive.command = (0.0, yaw, captured_at)
    finally:
        drive.done.set()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description='Pointing_Up の手を旋回のみで追従します。')
    parser.add_argument('--net-if', help='Go2側のネットワークインターフェース')
    add_config_argument(parser)
    args = parser.parse_args()
    settings = parse_settings(parser, args.config)

    try:
        with tracking_session(args.net_if, settings) as (camera, drive, recognizer):
            print('映像ウィンドウで r: 追従開始、Space: 停止、q / Esc: 終了', flush=True)
            track_camera(camera, drive, recognizer, settings)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, cv2.error) as exc:
        print(f'エラー: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
