"""カメラ取得、推論、通知のセッションを実行する。"""

import argparse
import asyncio
from collections import deque
from contextlib import suppress
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import signal
import sys
import time
from uuid import uuid4

import yaml
from make_code.presentation_events import publish

from . import go2_speaker as speaker
from .perception_settings import ModeSettings, Settings
from .vlm import (
    Frame,
    InferenceError,
    OpenRouterCredentialsError,
    request_payload,
    request_tools,
    validate_actions,
    validate_description,
)
from .world_state import Severity, WorldState


HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
CAMERA_WAIT_SECONDS = 10
MAX_FRAME_AGE_SECONDS = 3


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class FrameWindow:
    def __init__(self, size: int):
        self.frames: deque[Frame] = deque(maxlen=size)
        self.changed = asyncio.Condition()
        self.error: str | None = None

    async def capture(self, read_frame, interval: float) -> None:
        number = 0
        while True:
            started = time.monotonic()
            try:
                jpeg = await asyncio.to_thread(read_frame)
            except Exception as exc:
                async with self.changed:
                    self.frames.clear()
                    self.error = str(exc)
                    self.changed.notify_all()
            else:
                number += 1
                received_at = time.monotonic()
                async with self.changed:
                    if self.frames and received_at - self.frames[-1].received_at > interval + MAX_FRAME_AGE_SECONDS:
                        self.frames.clear()
                    self.frames.append(Frame(number, utc_now(), received_at, jpeg))
                    self.error = None
                    self.changed.notify_all()
            await asyncio.sleep(max(0, interval - (time.monotonic() - started)))

    async def next_window(self, after: int, timeout: float) -> list[Frame]:
        def ready():
            return (len(self.frames) == self.frames.maxlen and self.frames[-1].number > after
                    and time.monotonic() - self.frames[-1].received_at <= MAX_FRAME_AGE_SECONDS)

        try:
            async with self.changed:
                await asyncio.wait_for(self.changed.wait_for(ready), timeout)
                return list(self.frames)
        except asyncio.TimeoutError:
            detail = f" {self.error}" if self.error else ""
            raise InferenceError(f"必要な枚数の新しい前方画像を取得できませんでした。{detail}") from None


class Journal:
    def __init__(self, directory: Path, mode: int):
        self.path = directory / f"mode{mode}-{uuid4().hex}.jsonl"
        directory.mkdir(parents=True, exist_ok=True)

    def record(self, kind: str, data: dict) -> None:
        entry = {"logged_at": utc_now(), "type": kind, **data}
        with self.path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")


@dataclass
class SessionCost:
    total: Decimal = Decimal(0)
    reported: int = 0
    missing: int = 0

    def record(self, cost: Decimal | None) -> None:
        if cost is None:
            self.missing += 1
        else:
            self.total += cost
            self.reported += 1

    def announcement(self) -> str:
        if self.missing and not self.reported:
            return "今回のAPI使用料は確認できませんでした。"
        if 0 < self.total < Decimal("0.000001"):
            amount = "0.000001米ドル未満"
        else:
            dollars = f"{self.total:.6f}".rstrip("0").rstrip(".")
            amount = f"約{dollars}米ドル"
        text = f"今回のAPI使用料は、{amount}です。"
        if self.missing:
            text += f"金額を確認できなかったリクエストが{self.missing}件あります。"
        return text


@dataclass
class Notification:
    timestamp: str
    kind: str
    text: str
    hazard_key: str
    severity: Severity | None
    status: str = "queued"


class SpeechOutput:
    def __init__(self, output, world: WorldState, journal: Journal, *, warning_cooldown_seconds: float = 0):
        self.output = output
        self.world = world
        self.journal = journal
        self.warning_cooldown_seconds = warning_cooldown_seconds
        self.pending: asyncio.Queue[tuple[Notification, float]] = asyncio.Queue(maxsize=1)
        self.sending: Notification | None = None
        self.last_warnings: dict[str, tuple[float, Severity | None]] = {}

    def record(self, notice: Notification, status: str) -> None:
        notice.status = status
        try:
            self.journal.record("notification", asdict(notice))
        except OSError as exc:
            print(f"通知履歴を書き込めませんでした。{exc}", file=sys.stderr)

    def submit(self, notice: Notification, expires_at: float) -> None:
        now = time.monotonic()
        if notice.kind == "warning" and self.warning_cooldown_seconds > 0:
            cutoff = now - self.warning_cooldown_seconds
            self.last_warnings = {key: item for key, item in self.last_warnings.items() if item[0] > cutoff}
            _, severity = self.last_warnings.get(notice.hazard_key, (0, None))
            if self.sending is not None and self.sending.hazard_key == notice.hazard_key:
                severity = self.sending.severity
            if severity is not None and (notice.severity != "urgent" or severity == "urgent"):
                self.record(notice, "suppressed")
                return

        if self.pending.full():
            previous, previous_expiry = self.pending.get_nowait()
            self.pending.task_done()
            if (previous.severity == "urgent" and notice.severity != "urgent"
                    and now <= previous_expiry):
                self.pending.put_nowait((previous, previous_expiry))
                return
            self.record(previous, "superseded")

        self.record(notice, "queued")
        self.pending.put_nowait((notice, expires_at))

    async def run(self) -> None:
        while True:
            notice, expires_at = await self.pending.get()
            try:
                if time.monotonic() > expires_at:
                    self.record(notice, "expired")
                    continue
                if notice.kind == "warning":
                    hazards = self.world.snapshot()["hazards"]
                    if not any(hazard["key"] == notice.hazard_key for hazard in hazards):
                        self.record(notice, "cleared")
                        continue
                self.sending = notice
                self.record(notice, "sending")
                if not await self.output(notice.text, expires_at):
                    self.record(notice, "expired")
                    continue
                if notice.kind == "warning" and self.warning_cooldown_seconds > 0:
                    self.last_warnings[notice.hazard_key] = (time.monotonic(), notice.severity)
                self.record(notice, "sent")
                publish("speech", text=notice.text, target="Go2本体（送信完了）")
            except asyncio.CancelledError:
                self.record(notice, "cancelled")
                raise
            except Exception as exc:
                self.record(notice, "failed")
                print(f"読み上げに失敗しました（{type(exc).__name__}）。{exc}", file=sys.stderr)
            finally:
                self.sending = None
                self.pending.task_done()

    def cancel_pending(self) -> None:
        if not self.pending.empty():
            notice, _ = self.pending.get_nowait()
            self.pending.task_done()
            self.record(notice, "cancelled")


async def run_snapshot(profile: ModeSettings, read_frame, infer, output) -> int:
    window = FrameWindow(1)
    capture_task = asyncio.create_task(window.capture(read_frame, profile.frame_interval_seconds))
    try:
        frames = await window.next_window(0, CAMERA_WAIT_SECONDS)
    finally:
        capture_task.cancel()
        with suppress(asyncio.CancelledError):
            await capture_task

    description = validate_description(await infer(frames))
    if time.monotonic() - frames[0].received_at > profile.max_result_age_seconds:
        raise InferenceError("撮影から時間が経過したため、環境説明を破棄しました。")
    try:
        await output(description.text)
    except Exception as exc:
        raise RuntimeError(f"読み上げに失敗しました（{type(exc).__name__}）。{exc}") from exc
    return 0


def publish_health(path: Path, frame: Frame, max_age: float) -> None:
    """MCP併用時だけ、有効な推論が続いていることを同一PCの監督プロセスへ通知。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps({'pid': os.getpid(), 'ready_at': time.monotonic(),
                                    'expires_at': frame.received_at + max_age}), encoding='utf-8')
    os.replace(temporary, path)


async def run_session(mode: int, profile: ModeSettings, read_frame, infer, output,
                      world: WorldState, journal: Journal, *, max_inferences: int | None = None, status_file: Path | None = None) -> None:
    window = FrameWindow(profile.frames)
    speech = SpeechOutput(output, world, journal, warning_cooldown_seconds=profile.warning_cooldown_seconds)
    capture_task = asyncio.create_task(window.capture(read_frame, profile.frame_interval_seconds))
    speech_task = asyncio.create_task(speech.run())
    last_frame = 0
    next_inference = 0.0
    attempt = 0
    inference_count = 0
    accepted_count = 0
    capture_timeout = CAMERA_WAIT_SECONDS + (profile.frames - 1) * profile.frame_interval_seconds

    try:
        while max_inferences is None or inference_count < max_inferences:
            await asyncio.sleep(max(0, next_inference - time.monotonic()))
            attempt += 1
            request_started = False
            try:
                frames = await window.next_window(last_frame, capture_timeout)
                latest = frames[-1]
                last_frame = latest.number
                next_inference = time.monotonic() + profile.inference_interval_seconds
                inference_count += 1
                request_started = True
                actions = validate_actions(await infer(frames, world))
                expires_at = latest.received_at + profile.max_result_age_seconds
                if time.monotonic() > expires_at:
                    raise InferenceError("撮影から時間が経過したため、推論結果を破棄しました。")
                if not world.update_scene(actions.scene, latest.captured_at):
                    continue
                accepted_count += 1
                journal.record("inference", {"attempt": inference_count, "frames": len(frames),
                                            "observed_at": latest.captured_at,
                                            "result_age_seconds": round(time.monotonic() - latest.received_at, 3),
                                            "hazards": len(actions.scene.hazards),
                                            "speech_requested": actions.speech is not None})
                for event in actions.events:
                    journal.record("event", {"observed_at": latest.captured_at, **event.model_dump()})
                if actions.speech is not None:
                    message = actions.speech
                    severity = next((hazard.severity for hazard in actions.scene.hazards
                                     if hazard.key == message.hazard_key), None)
                    notice = Notification(utc_now(), message.kind, message.text, message.hazard_key, severity)
                    speech.submit(notice, expires_at)
                if status_file is not None:
                    publish_health(status_file, latest, profile.max_result_age_seconds)
            except OpenRouterCredentialsError:
                raise
            except InferenceError as exc:
                if max_inferences is not None and not request_started:
                    raise
                next_inference = max(next_inference, time.monotonic() + min(1, profile.inference_interval_seconds))
                print(f"Mode {mode} の推論（試行 {attempt}）に失敗しました。{exc}", file=sys.stderr)
        if max_inferences is not None and not accepted_count:
            raise InferenceError("指定回数の推論で有効な結果を取得できませんでした。")
        await speech.pending.join()
    finally:
        capture_task.cancel()
        speech_task.cancel()
        speech.cancel_pending()
        for task in (capture_task, speech_task):
            with suppress(asyncio.CancelledError):
                await task


def live_camera(interface: str | None):
    sdk = ROOT / "vendor" / "unitree_sdk2_python"
    if sdk.is_dir() and str(sdk) not in sys.path:
        sys.path.insert(0, str(sdk))
    from make_code.camera.go2_camera import create_client, get_jpeg, network_interface

    client = create_client(network_interface(interface))
    return lambda: get_jpeg(client)


async def interruptible(coroutine):
    """Python 3.10でも送信済み推論を残して、監視タスクだけを停止する。"""
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    previous = signal.getsignal(signal.SIGINT)
    installed = False
    requested = False

    def interrupt():
        nonlocal requested
        if requested:
            raise KeyboardInterrupt
        requested = True
        task.cancel()

    try:
        loop.add_signal_handler(signal.SIGINT, interrupt)
        installed = True
    except (NotImplementedError, RuntimeError):
        pass
    try:
        return await coroutine
    finally:
        if installed:
            loop.remove_signal_handler(signal.SIGINT)
            signal.signal(signal.SIGINT, previous)


def main(mode: int, argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Go2前方カメラの環境認識 Mode {mode}")
    parser.add_argument("--config", type=Path, default=HERE / "config.yaml", help="YAML設定ファイル")
    parser.add_argument("--env-file", type=Path, help="接続設定を読む .env。省略時は perception/.env を優先")
    parser.add_argument("--net-if", help="Go2用のネットワークインターフェース（GO2_NET_IFでも指定可）")
    parser.add_argument("--status-file", type=Path, help="MCP併用時の起動・推論更新通知ファイル")
    parser.add_argument("--max-inferences", type=int,
                        help="Mode 2・3の推論試行回数の上限。省略時はCtrl+Cまで監視")
    args = parser.parse_args(argv)
    if args.max_inferences is not None and (mode == 1 or args.max_inferences < 1):
        parser.error("--max-inferences はMode 2・3に正の整数で指定してください。")

    try:
        settings = Settings.load(args.config)
        profile = settings.profile(mode)
        prompt_path = HERE / "prompts" / f"mode{mode}.txt"
        prompt = prompt_path.read_text(encoding="utf-8-sig").strip()
        if not prompt:
            raise ValueError(f"{prompt_path.name} を空にできません。")
        env = speaker.read_env(args.env_file)
        key = (os.environ.get("OPENROUTER_API_KEY", "").strip()
               or (env.get("OPENROUTER_API_KEY") or "").strip())
        if not key:
            raise ValueError("環境変数または .env に OPENROUTER_API_KEY を設定してください。")
        robot_ip = os.environ.get("UNITREE_ROBOT_IP") or env.get("UNITREE_ROBOT_IP")
        aes_key = speaker.webrtc_aes_key(env)
        if not robot_ip:
            raise ValueError("UNITREE_ROBOT_IP にGo2のIPv4アドレスを設定してください。")
        robot_ip = str(IPv4Address(robot_ip))
        tts_engine = speaker.select_tts_engine("auto", speaker.DEFAULT_DICTIONARY, speaker.DEFAULT_VOICE)

        interface = args.net_if or os.environ.get("GO2_NET_IF") or env.get("GO2_NET_IF")
        # この環境ではDDS初期化後のドライバ読込でICE接続がタイムアウトした。
        # 音声単独テストと同じドライバを先に読み込み、カメラとの併用を可能にする。
        speaker.load_webrtc_driver()
        read_frame = live_camera(interface)
        cost = SessionCost() if mode in (2, 3) and settings.announce_api_cost else None
        in_flight: asyncio.Task | None = None

        async def infer(frames, state=None):
            nonlocal in_flight
            payload = request_payload(settings.model, prompt, mode, frames, state)
            if cost is None:
                return await asyncio.to_thread(request_tools, key, payload)
            # 停止された場合も、送信済みリクエストの費用を受け取ってから集計する。
            in_flight = asyncio.create_task(asyncio.to_thread(request_tools, key, payload, cost.record))
            return await asyncio.shield(in_flight)

        async def output(message):
            await speaker.speak_text(message, robot_ip=robot_ip, aes_key=aes_key,
                                     tts_engine=tts_engine, volume=settings.speech_volume)

        if mode == 1:
            return asyncio.run(run_snapshot(profile, read_frame, infer, output))

        journal = Journal(HERE / "logs", mode)
        world = WorldState(HERE / "data" / "world_state.json")
        stream = None
        if settings.speech_connection == "persistent" and not os.environ.get("GO2_AUDIO_LOCK"):
            stream = speaker.Go2AudioStream(robot_ip, aes_key, volume=settings.speech_volume)

        async def output_warning(message, expires_at):
            return await speaker.speak_text(message, robot_ip=robot_ip, aes_key=aes_key,
                                            stream=stream, expires_at=expires_at,
                                            tts_engine=tts_engine, volume=settings.speech_volume)

        async def monitor():
            try:
                if stream is not None:
                    try:
                        await stream.start()
                    except Exception as exc:
                        raise RuntimeError(f"監視用の音声接続を開始できませんでした。{exc}") from exc
                try:
                    await run_session(mode, profile, read_frame, infer, output_warning, world, journal,
                                      max_inferences=args.max_inferences, status_file=args.status_file)
                except asyncio.CancelledError:
                    return 130
                finally:
                    if cost is not None:
                        if in_flight is not None:
                            await asyncio.gather(in_flight, return_exceptions=True)
                        try:
                            await output_warning(cost.announcement(), None)
                        except Exception as exc:
                            print(f"API使用料の読み上げに失敗しました。{exc}", file=sys.stderr)
                        else:
                            if stream is not None:
                                await asyncio.sleep(1)  # 音声末尾が届いてから切断する。
                return 0
            finally:
                if stream is not None:
                    await stream.close()

        return asyncio.run(interruptible(monitor()))
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as exc:
        print(f"Mode {mode} を実行できませんでした。{exc}", file=sys.stderr)
        return 1
