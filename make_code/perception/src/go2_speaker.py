#!/usr/bin/env python3
"""外部PCで日本語音声を合成し、Go2本体のスピーカーへ送信する。"""

import argparse
import asyncio
import base64
from contextlib import suppress
from datetime import datetime, timezone
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import wave


DEFAULT_TEXT = "これは、ゴーツーのスピーカーの読み上げテストです。"
DEFAULT_DICTIONARY = Path("/var/lib/mecab/dic/open-jtalk/naist-jdic")
DEFAULT_VOICE = Path(
    "/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice"
)
LOCAL_OPEN_JTALK = Path(__file__).resolve().parents[1] / "data" / "open_jtalk"


def read_env(path: Path | None = None) -> dict:
    from dotenv import dotenv_values

    if path is None:
        directory = Path(__file__).resolve().parents[1]
        values = dict(dotenv_values(directory.parents[1] / ".env", encoding="utf-8-sig", interpolate=False))
        local = directory / ".env"
        if local.is_file():
            values.update(dotenv_values(local, encoding="utf-8-sig", interpolate=False))
        return values
    return dotenv_values(path, encoding="utf-8-sig", interpolate=False)


def webrtc_aes_key(env: dict) -> str | None:
    return (os.environ.get("UNITREE_GO2_AES_KEY") or os.environ.get("UNITREE_AES_128_KEY")
            or env.get("UNITREE_GO2_AES_KEY") or env.get("UNITREE_AES_128_KEY") or None)


def load_webrtc_driver():
    """既存の音声ドライバを読み込む。DDSカメラの初期化前にも呼ぶ。"""
    try:
        import unitree_webrtc_connect
    except ImportError as exc:
        raise RuntimeError("外部PCに unitree_webrtc_connect==2.3.0 をインストールしてください。") from exc
    return unitree_webrtc_connect


def open_jtalk_assets(dictionary: Path, voice: Path) -> tuple[str | None, Path, Path]:
    """既存の実行ファイル・指定資産を優先し、既定の資産がない場合はローカル配置を探す。"""
    command = shutil.which("open_jtalk")
    bundled = LOCAL_OPEN_JTALK / "usr" / "bin" / "open_jtalk"
    if command is None and bundled.is_file():
        command = str(bundled)
    if dictionary == DEFAULT_DICTIONARY and not dictionary.is_dir():
        candidate = next(LOCAL_OPEN_JTALK.rglob("sys.dic"), None)
        if candidate is not None:
            dictionary = candidate.parent
    if voice == DEFAULT_VOICE and not voice.is_file():
        candidate = next(LOCAL_OPEN_JTALK.rglob("*.htsvoice"), None)
        if candidate is not None:
            voice = candidate
    return command, dictionary, voice


def select_tts_engine(engine: str, dictionary: Path, voice: Path) -> str:
    """利用できる既存の日本語音声合成を選び、自動インストールはしない。"""
    if engine not in {"auto", "open_jtalk", "espeak"}:
        raise ValueError("音声合成はauto、open_jtalk、espeakから選んでください。")
    if engine != "auto":
        return engine
    command, dictionary, voice = open_jtalk_assets(dictionary, voice)
    if command and dictionary.is_dir() and voice.is_file():
        return "open_jtalk"
    from ctypes.util import find_library
    if find_library("espeak-ng"):
        return "espeak"
    raise RuntimeError("日本語の音声合成が見つかりません。既存のOpen JTalkかeSpeak NGを用意するか、--wavで音声を指定してください。")


def synthesize_espeak(text: str, output: Path) -> None:
    """既存の共有ライブラリをシステムPythonで使い、Condaとの衝突を避ける。"""
    system_python = Path("/usr/bin/python3")
    python = str(system_python) if system_python.is_file() else sys.executable
    result = subprocess.run(
        [python, "-B", str(Path(__file__).with_name("espeak_synth.py")), str(output)],
        input=text.encode("utf-8"), capture_output=True, timeout=30,
    )
    if result.returncode or not output.is_file():
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"eSpeak NGでWAVを生成できませんでした。{detail}")


def synthesize_japanese(text: str, output: Path, dictionary: Path, voice: Path,
                        *, engine: str = "auto") -> None:
    """利用可能な既存の音声合成でUTF-8テキストからPCM WAVを生成する。"""
    selected = select_tts_engine(engine, dictionary, voice)
    print(f"日本語の音声合成：{selected}", file=sys.stderr, flush=True)
    if selected == "espeak":
        synthesize_espeak(text, output)
        return
    command, dictionary, voice = open_jtalk_assets(dictionary, voice)
    if not dictionary.is_dir():
        raise ValueError(f"Open JTalkの辞書が見つかりません。{dictionary}")
    if not voice.is_file():
        raise ValueError(f"Open JTalkの音声モデルが見つかりません。{voice}")
    environment = None
    if command == str(LOCAL_OPEN_JTALK / "usr" / "bin" / "open_jtalk"):
        environment = os.environ.copy()
        lib = LOCAL_OPEN_JTALK / "usr" / "lib"
        directories = [str(path) for path in lib.iterdir() if path.is_dir()]
        if environment.get("LD_LIBRARY_PATH"):
            directories.append(environment["LD_LIBRARY_PATH"])
        environment["LD_LIBRARY_PATH"] = os.pathsep.join(directories)
    try:
        result = subprocess.run(
            [command or "open_jtalk", "-x", str(dictionary), "-m", str(voice), "-ow", str(output)],
            input=(text + "\n").encode("utf-8"),
            capture_output=True,
            timeout=30,
            env=environment,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("外部PCにOpen JTalkをインストールしてください。") from exc
    if result.returncode or not output.is_file():
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Open JTalkでWAVを生成できませんでした。{detail}")


def wav_duration(path: Path) -> float:
    """PCM WAVを検証し、秒数を返す。"""
    try:
        with wave.open(str(path), "rb") as audio:
            if not audio.getnframes():
                raise ValueError(f"WAVに再生できる音声がありません。{path}")
            audio.setpos(audio.getnframes() - 1)
            if len(audio.readframes(1)) != audio.getnchannels() * audio.getsampwidth():
                raise ValueError(f"WAVの音声データが途中で途切れています。{path}")
            return audio.getnframes() / audio.getframerate()
    except (EOFError, wave.Error) as exc:
        raise ValueError(f"PCM WAVを開けません。{path}") from exc


class Go2AudioStream:
    """Go2とのWebRTC接続を保持。既定は実機で確認したAudioHub経路を使う。"""

    def __init__(self, robot_ip: str, aes_key: str | None = None, *, volume: int | None = None,
                 playback: str = "audiohub"):
        self.ip = str(IPv4Address(robot_ip))
        if aes_key is not None and not re.fullmatch(r"[0-9a-fA-F]{32}", aes_key):
            raise ValueError("WebRTCのAES鍵は32桁の16進数で指定してください。")
        self.aes_key = aes_key
        if playback not in {"audiohub", "stream"}:
            raise ValueError("WebRTCの再生方式はaudiohubまたはstreamを指定してください。")
        self.playback = playback
        self.api_results = []
        if volume is not None and (type(volume) is not int or not 0 <= volume <= 10):
            raise ValueError("音量は0〜10で指定してください。")
        self.volume = volume
        self.original_volume = None
        self.restored_volume = None
        self.connection = None
        self.track = None
        self.ready: asyncio.Future | None = None
        self.warmup_deadline = 0.0

    async def start(self) -> None:
        if self.connection is not None:
            if self.connection.pc.connectionState not in {"failed", "closed", "disconnected"}:
                return
            await self.close()
        driver = load_webrtc_driver()
        self.connection = driver.UnitreeWebRTCConnection(driver.WebRTCConnectionMethod.LocalSTA,
                                                       ip=self.ip, aes_128_key=self.aes_key)
        try:
            await asyncio.wait_for(self.connection.connect(), timeout=30)
            if self.volume is not None:
                self.original_volume = await self._get_volume(self.connection)
                if self.volume != self.original_volume:
                    await self._set_volume(self.connection, self.volume)
                print(f"WebRTC音声送信：音量 {self.volume}/10（終了時に{self.original_volume}へ復元）", flush=True)
            if self.playback == "audiohub":
                return
            self.track = driver.QueuedAudioTrack()
            self.connection.pc.addTrack(self.track)
            # 空のPCMを無音区間の末尾に並べ、送信開始可能になった時点を検出する。
            self.ready = self.track.enqueue_pcm(b"")
            self.warmup_deadline = time.monotonic() + 30
        except driver.AesKeyRequiredError:
            await self.close()
            raise RuntimeError("このGo2のWebRTCには機体固有のAES鍵が必要です。UNITREE_GO2_AES_KEYを.envに設定するか、--transport ddsで既存SDK経由を試してください。") from None
        except driver.AesKeyRejectedError:
            await self.close()
            raise RuntimeError("WebRTCのAES鍵が拒否されました。対象のGo2の鍵を確認してください。") from None
        except (Exception, asyncio.CancelledError):
            await self.close()
            raise

    @staticmethod
    async def _service_request(connection, topic: str, api_id: int, parameter: dict | None = None):
        options = {"api_id": api_id}
        if parameter is not None:
            options["parameter"] = parameter
        response = await asyncio.wait_for(
            connection.datachannel.pub_sub.publish_request_new(topic, options), timeout=3)
        data = response.get("data", {})
        code = data.get("header", {}).get("status", {}).get("code")
        if code != 0:
            raise RuntimeError(f"本体のAPIに失敗しました。API：{api_id}、応答コード：{code}")
        return data.get("data") or "{}"

    @staticmethod
    async def _vui_request(connection, api_id: int, parameter: dict | None = None):
        data = await Go2AudioStream._service_request(connection, "rt/api/vui/request", api_id, parameter)
        return json.loads(data)

    async def _audiohub_request(self, api_id: int, parameter: dict):
        await self._service_request(self.connection, "rt/api/audiohub/request", api_id, parameter)
        self.api_results.append({"api_id": api_id, "code": 0})

    async def _get_volume(self, connection) -> int:
        value = (await self._vui_request(connection, 1004)).get("volume")
        if type(value) is not int or not 0 <= value <= 10:
            raise RuntimeError("本体の音量を取得できません。")
        return value

    async def _set_volume(self, connection, value: int) -> None:
        await self._vui_request(connection, 1003, {"volume": value})
        deadline = time.monotonic() + 2.0
        while True:
            if await self._get_volume(connection) == value:
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"音量が{value}に変わったことを確認できません。")
            await asyncio.sleep(0.1)

    async def play(self, wav_path: Path, expires_at: float | None = None) -> bool:
        if expires_at is not None and time.monotonic() >= expires_at:
            return False
        duration = wav_duration(wav_path)
        await self.start()
        if self.playback == "audiohub":
            try:
                return await self._play_audiohub(wav_path, duration, expires_at)
            except Exception:
                # コマンド経路が切れても、PeerConnectionの状態がすぐには変わらないことがある。
                with suppress(Exception):
                    await self.close()
                raise
        track, ready = self.track, self.ready
        assert track is not None and ready is not None
        deadline = self.warmup_deadline if expires_at is None else min(self.warmup_deadline, expires_at)
        try:
            await asyncio.wait_for(asyncio.shield(ready), timeout=max(0, deadline - time.monotonic()))
        except asyncio.TimeoutError:
            if expires_at is not None and expires_at <= self.warmup_deadline:
                return False
            await self.close()
            raise

        if expires_at is not None and time.monotonic() >= expires_at:
            return False
        audio = await asyncio.to_thread(track.decode, str(wav_path))
        if expires_at is not None and time.monotonic() >= expires_at:
            return False
        try:
            await asyncio.wait_for(track.enqueue_pcm(audio), timeout=duration + 30)
        except asyncio.CancelledError:
            track.clear()
            raise
        except asyncio.TimeoutError:
            await self.close()
            raise
        return True

    async def _play_audiohub(self, wav_path: Path, duration: float, expires_at: float | None) -> bool:
        encoded = base64.b64encode(await asyncio.to_thread(wav_path.read_bytes)).decode("ascii")
        blocks = [encoded[offset:offset + 16384] for offset in range(0, len(encoded), 16384)]
        if expires_at is not None and time.monotonic() >= expires_at:
            return False
        try:
            await self._audiohub_request(4001, {})
            for index, block in enumerate(blocks, 1):
                if expires_at is not None and time.monotonic() >= expires_at:
                    return False
                await self._audiohub_request(4003, {
                    "current_block_size": len(block), "block_content": block,
                    "current_block_index": index, "total_block_number": len(blocks),
                })
            print(f"WebRTC AudioHub：音声を送信しました（{duration:.2f}秒）。", flush=True)
            # API応答は再生完了の通知ではない。再生中は接続とテスト音量を維持する。
            await asyncio.sleep(duration + 2.0)
            return True
        finally:
            # 途中失敗・キャンセルでも拡声器モードを終了する。ファイル登録はしない。
            await self._audiohub_request(4002, {})

    async def close(self) -> None:
        connection, track, ready = self.connection, self.track, self.ready
        self.connection = self.track = self.ready = None
        if ready is not None:
            ready.cancel()
        try:
            if track is not None:
                track.stop()
        finally:
            if connection is not None:
                try:
                    if self.original_volume is not None:
                        await self._set_volume(connection, self.original_volume)
                        self.restored_volume = self.original_volume
                finally:
                    self.original_volume = None
                    await connection.disconnect()


async def play_on_go2(wav_path: Path, *, robot_ip: str | None = None, aes_key: str | None = None,
                      transport: str = "webrtc", net_if: str | None = None,
                      volume: int | None = None, report: dict | None = None,
                      webrtc_playback: str = "audiohub", expires_at: float | None = None) -> bool:
    if expires_at is not None and time.monotonic() >= expires_at:
        return False
    if transport == "dds":
        from .dds_speaker import play_wav
        result = await asyncio.to_thread(play_wav, wav_path, net_if=net_if, volume=volume)
        if report is not None:
            report.update(result)
        return True
    if robot_ip is None:
        raise ValueError("WebRTC接続先のIPアドレスが必要です。")
    stream = Go2AudioStream(robot_ip, aes_key, volume=volume, playback=webrtc_playback)
    try:
        if not await stream.play(wav_path, expires_at):
            return False
        if stream.playback == "stream":
            await asyncio.sleep(1)  # 音声トラックの末尾が届く時間を確保する。
        if report is not None:
            report.update(transport="webrtc", playback=stream.playback,
                          status="audiohub_requests_completed" if stream.playback == "audiohub" else "audio_track_sent",
                          audible_confirmation="not_confirmed", volume_before=stream.original_volume,
                          volume_during=volume, duration_seconds=wav_duration(wav_path),
                          api_results=list(stream.api_results), file_upload_api_used=False)
        return True
    finally:
        await stream.close()
        if report is not None and volume is not None:
            report["volume_after"] = stream.restored_volume


async def speak_text(text: str, *, robot_ip: str | None = None, aes_key: str | None = None,
                     dictionary: Path = DEFAULT_DICTIONARY, voice: Path = DEFAULT_VOICE,
                     stream: Go2AudioStream | None = None, expires_at: float | None = None,
                     tts_engine: str = "auto", transport: str = "webrtc",
                     net_if: str | None = None, volume: int | None = None,
                     report: dict | None = None, webrtc_playback: str = "audiohub") -> bool:
    if expires_at is not None and time.monotonic() >= expires_at:
        return False
    with TemporaryDirectory(prefix="go2-speaker-") as directory:
        wav = Path(directory) / "speech.wav"
        if report is not None:
            report["tts_engine"] = select_tts_engine(tts_engine, dictionary, voice)
        synthesis = asyncio.create_task(asyncio.to_thread(synthesize_japanese, text, wav, dictionary, voice,
                                                         engine=tts_engine))
        try:
            await asyncio.shield(synthesis)
        except asyncio.CancelledError:
            # 合成プロセスがWAVの使用を終えてから一時ディレクトリを削除する。
            await asyncio.gather(synthesis, return_exceptions=True)
            raise
        from .audio_guard import audio_slot
        async with audio_slot(expires_at) as acquired:
            if not acquired:
                return False
            if stream is not None:
                return await stream.play(wav, expires_at)
            return await play_on_go2(wav, robot_ip=robot_ip, aes_key=aes_key, transport=transport,
                                     net_if=net_if, volume=volume, report=report,
                                     webrtc_playback=webrtc_playback, expires_at=expires_at)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="読み上げる日本語。省略時はテスト文を使用")
    source.add_argument("--wav", type=Path, help="外部PCで用意したPCM WAV")
    parser.add_argument("--ip", help="Go2のIPv4アドレス（.env や環境変数 UNITREE_ROBOT_IP でも指定可）")
    parser.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY, help="Open JTalkの辞書ディレクトリ")
    parser.add_argument("--voice", type=Path, default=DEFAULT_VOICE, help="Open JTalkの .htsvoice ファイル")
    parser.add_argument("--tts", choices=("auto", "open_jtalk", "espeak"), default="auto",
                        help="既存の音声合成を選択。autoはOpen JTalk、次にeSpeak NGを使用")
    parser.add_argument("--env-file", type=Path, help="接続設定を読む.env。省略時はperception/.envを優先")
    parser.add_argument("--transport", choices=("webrtc", "dds"), default="webrtc",
                        help="音声送信経路。ddsは既存SDKのAudioHub拡声器APIを使用")
    parser.add_argument("--webrtc-playback", choices=("audiohub", "stream"), default="audiohub",
                        help="WebRTC再生方式。既定は実機で確認したAudioHub拡声器API。streamは音声トラック")
    parser.add_argument("--net-if", help="DDS接続用NIC。省略時はGO2_NET_IFを使用")
    parser.add_argument("--volume", type=int, choices=range(0, 11), metavar="0..10",
                        help="テスト中だけ設定する音量。終了時に元の値へ戻す")
    parser.add_argument("--report", type=Path, help="送信結果をJSONで保存。実際の聞き取りは別途確認")
    args = parser.parse_args(argv)

    message = DEFAULT_TEXT if args.text is None else " ".join(args.text.split())
    if not message or "\x00" in message:
        parser.error("--text には読み上げる文字列を指定してください。")

    try:
        env = read_env(args.env_file)
        robot_ip = args.ip if args.ip is not None else os.environ.get("UNITREE_ROBOT_IP") or env.get("UNITREE_ROBOT_IP")
        if args.transport == "webrtc" and not robot_ip:
            parser.error("実機に接続するには --ip または UNITREE_ROBOT_IP を指定してください。")
        robot_ip = str(IPv4Address(robot_ip)) if robot_ip else None
        aes_key = webrtc_aes_key(env)
        net_if = args.net_if or os.environ.get("GO2_NET_IF") or env.get("GO2_NET_IF")
        if args.transport == "dds" and not net_if:
            parser.error("DDSには--net-ifまたはGO2_NET_IFを指定してください。")
        report = {"started_at": datetime.now(timezone.utc).isoformat(),
                  "source": "wav" if args.wav is not None else "tts"}
        if args.wav is not None:
            asyncio.run(play_on_go2(args.wav, robot_ip=robot_ip, aes_key=aes_key,
                                   transport=args.transport, net_if=net_if, volume=args.volume, report=report,
                                   webrtc_playback=args.webrtc_playback))
        else:
            asyncio.run(speak_text(message, robot_ip=robot_ip, aes_key=aes_key,
                                   dictionary=args.dictionary, voice=args.voice, tts_engine=args.tts,
                                   transport=args.transport, net_if=net_if, volume=args.volume, report=report,
                                   webrtc_playback=args.webrtc_playback))
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        if args.report is not None:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("音声送信と終了処理が完了しました。本体での聞き取りは別途確認してください。", flush=True)
        return 0
    except (asyncio.TimeoutError, TimeoutError, subprocess.TimeoutExpired):
        print("失敗。音声合成、Go2への接続、または音声送信がタイムアウトしました。", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("中断しました。", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"失敗（{type(exc).__name__}）。{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
