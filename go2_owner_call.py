#!/usr/bin/env python3
"""Go2の小型リモコンとの距離を監視し、離れたら音声で知らせる。"""

import argparse
import asyncio
from collections import deque
from contextlib import suppress
import math
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import time

from make_code.presentation_events import publish

UWB_TOPIC = "rt/uwbstate"
STALE_SECONDS = 0.5
DEFAULT_HOLD_SECONDS = 5.0
MAX_MISSING_RATIO = 0.5
STOP_STATE_TOPIC = "rt/sportmodestate"
STOP_STATE_MAX_AGE = 0.25
STOP_STILL_SECONDS = 0.3
STOP_CONFIRM_TIMEOUT = 2.0
CALLOUT_TEXT = "ここだよ。"


class Separation:
    def __init__(self, far_m, near_m, hold_s):
        self.far_m = far_m
        self.near_m = near_m
        self.hold_s = hold_s
        self.last_sample = None
        self.far_since = None
        self.announced = False
        self.far_intervals = deque()

    def observe(self, now, distance_m, error_state):
        self.last_sample = now

        if error_state != 0 or not math.isfinite(distance_m) or distance_m <= 0:
            self.far_since = None
            self.far_intervals.clear()
        elif distance_m < self.far_m:
            self.far_since = None
            self.far_intervals.clear()
            if distance_m <= self.near_m:
                self.announced = False
        else:
            if self.far_since is None:
                self.far_since = now
            self._prune(now)
            # 有効な範囲外データは受信から0.5秒間をカバーする。重複分は二重計上しない。
            if self.far_intervals and self.far_intervals[-1][1] >= now:
                self.far_intervals[-1][1] = now + STALE_SECONDS
            else:
                self.far_intervals.append([now, now + STALE_SECONDS])

    def _prune(self, now):
        while self.far_intervals and self.far_intervals[0][1] <= now - self.hold_s:
            self.far_intervals.popleft()

    def missing_ratio(self, now):
        """直近の判定窓で、有効な範囲外データがカバーしない時間の割合。"""
        self._prune(now)
        if self.hold_s == 0:
            return 0.0
        start = now - self.hold_s
        received = sum(max(0.0, min(end, now) - max(begin, start))
                       for begin, end in self.far_intervals)
        return max(0.0, min(1.0, 1.0 - received / self.hold_s))

    def is_far(self, now):
        return (self.far_since is not None
                and now - self.far_since >= self.hold_s
                and now - self.last_sample <= STALE_SECONDS
                and self.missing_ratio(now) <= MAX_MISSING_RATIO)

    def take_alert(self, now):
        if self.announced or not self.is_far(now):
            return False
        self.announced = True
        return True


def connect_uwb(net_if):
    sdk = Path(__file__).resolve().parent / "vendor/unitree_sdk2_python"
    if sdk.is_dir():
        sys.path.insert(0, str(sdk))
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
    from unitree_sdk2py.idl.unitree_go.msg.dds_ import UwbState_

    ChannelFactoryInitialize(0, net_if)
    return ChannelSubscriber(UWB_TOPIC, UwbState_)


class MotionStop:
    def __init__(self, client, subscriber):
        self.client = client
        self.subscriber = subscriber
        self.lock = threading.Lock()
        self.last_sample = None
        self.still_since = None
        self.error_code = None

    def receive(self, message):
        with self.lock:
            now = time.monotonic()
            self.error_code = message.error_code
            # NaNや無限大も、しきい値以下という判定を通らない。
            still = (message.error_code == 0 and math.hypot(*message.velocity) <= 0.03
                     and abs(message.yaw_speed) <= 0.05)
            if not still:
                self.still_since = None
            elif (self.still_since is None or self.last_sample is None
                  or now - self.last_sample > STOP_STATE_MAX_AGE):
                self.still_since = now
            self.last_sample = now

    async def stop(self):
        failure = None
        for _ in range(3):
            try:
                code = await asyncio.to_thread(self.client.StopMove)
                if code == 0:
                    break
                failure = f"応答コード {code}"
            except Exception as exc:
                failure = str(exc)
        else:
            raise RuntimeError(f"Go2の停止要求を確認できません（{failure}）。リモコンで停止してください。")

        accepted_at = time.monotonic()
        with self.lock:
            self.still_since = None
        while time.monotonic() - accepted_at < STOP_CONFIRM_TIMEOUT:
            with self.lock:
                if (self.still_since is not None
                        and time.monotonic() - self.last_sample <= STOP_STATE_MAX_AGE
                        and self.last_sample - self.still_since >= STOP_STILL_SECONDS):
                    return
            await asyncio.sleep(0.05)
        with self.lock:
            state = ("運動状態が未受信" if self.error_code is None
                     else f"最後の運動状態コード {self.error_code}")
        raise RuntimeError(f"Go2は停止要求に応答しましたが、静止を確認できません（{state}）。"
                           "リモコンで停止してください。")


def connect_motion_stop():
    # connect_uwb() が初期化した同じDDS接続を使う。
    from unitree_sdk2py.core.channel import ChannelSubscriber
    from unitree_sdk2py.go2.sport.sport_client import SportClient
    from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_

    client = SportClient()
    client.SetTimeout(0.5)
    client.Init()
    subscriber = ChannelSubscriber(STOP_STATE_TOPIC, SportModeState_)
    return MotionStop(client, subscriber)


async def monitor(subscriber, args, play=None, *, report=None, stop=None):
    if report is None:
        def report(message):
            print(message, flush=True)

    separation = Separation(args.far_m, args.near_m, args.hold_s)
    lock = threading.Lock()
    latest = None
    playback = None

    def receive(message):
        nonlocal latest
        with lock:
            now = time.monotonic()
            latest = message
            separation.observe(now, message.distance_est, message.error_state)

    async def announce(far_since):
        def still_far():
            with lock:
                return (separation.far_since == far_since
                        and separation.is_far(time.monotonic()))

        if not still_far():
            return
        try:
            if await play(still_far):
                publish("speech", text=CALLOUT_TEXT, target="Go2本体" if args.speaker == "go2" else "PC")
        except Exception as exc:
            print(f"呼びかけ音声を再生できませんでした。{exc}", file=sys.stderr, flush=True)
            publish("event", message="呼びかけ音声の再生に失敗")
        finally:
            if stop is not None:
                await stop()
                report("停止指令に応答し、Go2の速度が停止判定の範囲内に収まりました。")
                publish("event", message="呼びかけ後の静止を確認")

    def health(now, valid):
        path = getattr(args, 'status_file', None)
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name+'.tmp')
            temporary.write_text(json.dumps({'pid':os.getpid(),'updated_at':now,'uwb_fresh':valid}), encoding='utf-8')
            os.replace(temporary,path)

    subscriber.Init(receive)
    try:
        report(f"{UWB_TOPIC} を監視しています。終了は Ctrl+C。")
        last_report = None
        next_report = 0.0
        next_display = 0.0
        last_display = None
        while True:
            if playback is not None and playback.done():
                finished, playback = playback, None
                await finished
            with lock:
                now = time.monotonic()
                sample = latest
                fresh = sample is not None and now - separation.last_sample <= STALE_SECONDS
                alert = (not args.check and playback is None
                         and separation.take_alert(now))
                far_since = separation.far_since
                valid = (fresh and sample.error_state == 0 and math.isfinite(sample.distance_est)
                         and sample.distance_est > 0)
                if not fresh:
                    display = "stale"
                elif not valid:
                    display = "invalid"
                elif separation.is_far(now):
                    display = "far"
                else:
                    display = "pending" if far_since is not None else "near"
            if display != last_display or now >= next_display:
                health(now, valid)
                publish("uwb", distance=sample.distance_est if valid else None, separation=display)
                last_display = display
                next_display = now + 0.2
            if args.check and fresh and now >= next_report:
                report(f"distance_est={sample.distance_est:.3f}  orientation_est={sample.orientation_est:.3f}"
                       f"  yaw_est={sample.yaw_est:.3f}"
                       f"  error_state={sample.error_state}  enabled_from_app={sample.enabled_from_app}")
                next_report = now + 0.5
            if not fresh and last_report is not False:
                report("UWB受信待ち。小型リモコンの電源とGo2とのペアリングを確認してください。")
            last_report = fresh
            if alert:
                report(f"ここだよ（リモコンとの距離 {sample.distance_est:.2f} m）")
                publish("event", message="呼びかけ条件成立" if play is not None else "呼びかけ条件成立（試験モード）")
                if play is not None:
                    playback = asyncio.create_task(announce(far_since))
            await asyncio.sleep(0.05)
    finally:
        try:
            if playback is not None:
                with suppress(asyncio.CancelledError):
                    # 進行中の発話後に停止する設定では、停止確認まで待つ。
                    if stop is None:
                        playback.cancel()
                    await playback
        finally:
            subscriber.Close()


async def run_monitor(args):
    if args.check or args.dry_run:
        await monitor(connect_uwb(args.net_if), args)
        return

    from make_code.perception.src.owner_call_audio import Go2Speaker, pc_audio_command, play_on_pc
    from make_code.perception.src.tts import save_speech

    with TemporaryDirectory(prefix="go2-owner-call-") as directory:
        wav = Path(directory) / "koko-dayo.wav"
        if args.speaker == "pc":
            save_speech(CALLOUT_TEXT, wav)
            command = pc_audio_command(wav)

            async def play(still_far):
                if still_far():
                    await play_on_pc(command)
                    return True
                return False

            await monitor(connect_uwb(args.net_if), args, play)
            return

        from dotenv import dotenv_values

        root = Path(__file__).resolve().parent
        config = {**dotenv_values(root / ".env", interpolate=False),
                  **dotenv_values(root / "make_code/perception/.env", interpolate=False),
                  **os.environ}
        ip = args.ip or config.get("UNITREE_ROBOT_IP")
        if not ip:
            raise ValueError("Go2のIPを --ip または UNITREE_ROBOT_IP で指定してください。")
        speaker = Go2Speaker(ip, config.get("UNITREE_GO2_AES_KEY") or config.get("UNITREE_AES_128_KEY"))
        save_speech(CALLOUT_TEXT, wav)

        async def play(still_far):
            from make_code.perception.src.audio_guard import audio_slot
            async with audio_slot(keep_waiting=still_far) as acquired:
                if not acquired:
                    return False
                try:
                    return await speaker.play(wav, still_far)
                finally:
                    if os.environ.get('GO2_AUDIO_LOCK'):
                        await speaker.close()

        try:
            if os.environ.get('GO2_AUDIO_LOCK'):
                from make_code.perception.src.audio_guard import audio_slot
                async with audio_slot():
                    try:
                        await speaker.start()  # 起動時に接続・認証を確認し、接続を占有しない。
                    finally:
                        await speaker.close()
            else:
                await speaker.start()
            uwb = connect_uwb(args.net_if)
            if args.stop_after_audio:
                stopper = connect_motion_stop()
                stopper.subscriber.Init(stopper.receive, 1)
                try:
                    await monitor(uwb, args, play, stop=stopper.stop)
                finally:
                    stopper.subscriber.Close()
            else:
                await monitor(uwb, args, play)
        finally:
            await speaker.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status-file", type=Path, help="MCP常駐監視の稼働通知")
    parser.add_argument("--net-if", default=os.environ.get("GO2_NET_IF"), help="Go2接続用NIC名")
    parser.add_argument("--far-m", type=float, default=3.0, help="通知距離（既定 3 m）")
    parser.add_argument("--near-m", type=float, default=2.0, help="再通知できる距離（既定 2 m）")
    parser.add_argument("--hold-s", type=float, default=DEFAULT_HOLD_SECONDS,
                        help="範囲外の判定窓（既定5秒、欠測時間が50%%以下で通知）")
    parser.add_argument("--speaker", choices=("go2", "pc"), default="go2", help="再生先（既定 Go2本体）")
    parser.add_argument("--ip", help="WebRTC接続先のGo2のIPv4アドレス")
    parser.add_argument("--stop-after-audio", action="store_true",
                        help="Go2での発話後に停止指令を送る（音声再生エラー時も停止を試みる）")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="UWBの受信値を表示する")
    modes.add_argument("--dry-run", action="store_true", help="通知を端末に表示する")
    args = parser.parse_args(argv)
    if not args.net_if:
        from make_code.camera.go2_camera import configured_interface, network_interface
        try:
            args.net_if = network_interface(configured_interface())
        except (OSError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
    if args.stop_after_audio and (args.check or args.dry_run or args.speaker != "go2"):
        parser.error("--stop-after-audio は Go2本体で音声を再生するときに指定してください。")
    if not (0 < args.near_m < args.far_m < math.inf and 0 <= args.hold_s < math.inf):
        parser.error("距離と時間は有限値で 0 < near-m < far-m、hold-s >= 0 にしてください。")

    try:
        asyncio.run(run_monitor(args))
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"Go2呼びかけ機能を終了しました。{exc}", file=sys.stderr)
        publish("event", message="呼びかけ監視を終了しました。詳細は実行端末を確認してください。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
