#!/usr/bin/env python3
"""Follow a Pointing_Up hand with rotation and forward movement."""

import argparse
from dataclasses import replace
import subprocess
import sys
import time

import cv2

if __package__:
    from .test.hand_detect import draw_result
    from .test.settings import add_config_argument, parse_settings, validate_stop_size
    from .test.track_turn import (
        Tracker, detected_hands, pointing_candidate, recognize_frame, tracking_session,
    )
else:
    from test.hand_detect import draw_result
    from test.settings import add_config_argument, parse_settings, validate_stop_size
    from test.track_turn import (
        Tracker, detected_hands, pointing_candidate, recognize_frame, tracking_session,
    )


WINDOW = 'Go2 Hand Following'


def follow_camera(camera, drive, recognizer, settings):
    tracker = Tracker(settings, keep_armed_on_loss=True)
    stop_size = settings.stop_size
    last_timestamp_ms = -1
    stopped_status = 'Stopped (r: start)'
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    try:
        while drive is None or not drive.fault:
            frame, result, captured_at, last_timestamp_ms = recognize_frame(
                camera, recognizer, last_timestamp_ms)
            fresh = time.monotonic() - captured_at <= settings.max_frame_age_seconds
            hands = detected_hands(result, settings.min_gesture_score) if fresh else []
            size_hand = pointing_candidate(hands)
            if tracker.tracking:
                # A hand brought close may change size or lose its gesture label abruptly.
                nearby = [hand for hand in hands if hand.is_near(tracker.previous)]
                if size_hand not in nearby:
                    size_hand = nearby[0] if len(nearby) == 1 else None
            forward = yaw = 0.0
            status = 'Size preview'

            if drive is not None:
                if tracker.armed and size_hand is not None and size_hand.size >= stop_size:
                    tracker.reset()
                    stopped_status = 'Size limit reached (r: restart)'
                yaw = tracker.update(hands, captured_at)
                if tracker.tracking and abs(tracker.previous.x - 0.5) <= settings.yaw_deadband:
                    remaining = 1.0 - tracker.previous.size / stop_size
                    scale = remaining / (1.0 - settings.slowdown_start_ratio)
                    forward = settings.max_forward_speed_mps * max(0.0, min(1.0, scale))
                if not (forward or yaw):
                    drive.command = (0.0, 0.0, captured_at)

                status = stopped_status
                if tracker.armed:
                    status = 'Waiting for Pointing_Up'
                    if tracker.tracking:
                        status = 'Turning' if yaw else 'Moving forward'

            draw_result(frame, result)
            size_text = f'{size_hand.size:.3f}' if size_hand is not None else '--'
            if stop_size is not None:
                size_text += f' / {stop_size:.3f}'
            height = frame.shape[0]
            cv2.putText(frame, f'{status} | palm size {size_text}', (10, height - 34),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.putText(frame, f'Forward {forward:.2f} m/s | yaw {yaw:+.2f} rad/s',
                        (10, height - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                        (255, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if drive is not None:
                if key == ord(' '):
                    tracker.reset()
                    stopped_status = 'Stopped (r: restart)'
                    forward = yaw = 0.0
                elif key == ord('r') and not tracker.armed:
                    tracker.reset(armed=True)
                drive.command = (forward, yaw, captured_at)
    finally:
        if drive is not None:
            drive.done.set()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description='Pointing_Up の手を旋回と前進で追従します。')
    parser.add_argument('--net-if', help='Go2側のネットワークインターフェース')
    parser.add_argument('--stop-size', type=float, help='設定ファイルの stop_size を上書き')
    add_config_argument(parser)
    args = parser.parse_args()
    settings = parse_settings(parser, args.config)
    if args.stop_size is not None:
        try:
            validate_stop_size(args.stop_size)
        except ValueError as exc:
            parser.error(f'--stop-size: {exc}')
        settings = replace(settings, stop_size=args.stop_size)

    try:
        with tracking_session(args.net_if, settings, with_motion=settings.stop_size is not None,
                              expire_as_fault=False) as (camera, drive, recognizer):
            if drive is None:
                print('Pointing_Up の手を映し、palm size を確認してください。q / Esc: 終了', flush=True)
            else:
                print('映像ウィンドウで r: 追従開始、Space: 停止、q / Esc: 終了', flush=True)
            follow_camera(camera, drive, recognizer, settings)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, cv2.error) as exc:
        print(f'エラー: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
