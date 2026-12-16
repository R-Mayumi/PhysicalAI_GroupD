#!/usr/bin/env python3
"""外部PCで日本語音声を合成し、Go2本体のスピーカーへ送信する。"""

import argparse
import asyncio
from ipaddress import IPv4Address
import os
from pathlib import Path
import re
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


def read_env(path: Path | None = None) -> dict:
    from dotenv import dotenv_values

    if path is None:
        directory = Path(__file__).resolve().parents[1]
        path = directory / ".env"
        if not path.is_file():
            path = directory.parents[1] / ".env"
    return dotenv_values(path, encoding="utf-8-sig", interpolate=False)


def synthesize_japanese(text: str, output: Path, dictionary: Path, voice: Path) -> None:
    """Open JTalkでUTF-8のテキストからPCM WAVを生成する。"""
    if not dictionary.is_dir():
        raise ValueError(f"Open JTalkの辞書が見つかりません。{dictionary}")
    if not voice.is_file():
        raise ValueError(f"Open JTalkの音声モデルが見つかりません。{voice}")
    try:
        result = subprocess.run(
            ["open_jtalk", "-x", str(dictionary), "-m", str(voice), "-ow", str(output)],
            input=(text + "\n").encode("utf-8"),
            capture_output=True,
            timeout=30,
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
    """Go2との接続と送信用音声トラックを発話間で維持する。"""

    def __init__(self, robot_ip: str, aes_key: str | None = None):
        self.ip = str(IPv4Address(robot_ip))
        if aes_key is not None and not re.fullmatch(r"[0-9a-fA-F]{32}", aes_key):
            raise ValueError("WebRTCのAES鍵は32桁の16進数で指定してください。")
        self.aes_key = aes_key
        self.connection = None
        self.track = None
        self.ready: asyncio.Future | None = None
        self.warmup_deadline = 0.0

    async def start(self) -> None:
        if self.connection is not None:
            if self.connection.pc.connectionState not in {"failed", "closed", "disconnected"}:
                return
            await self.close()
        try:
            from unitree_webrtc_connect import QueuedAudioTrack, UnitreeWebRTCConnection, WebRTCConnectionMethod
        except ImportError as exc:
            raise RuntimeError("外部PCに unitree_webrtc_connect==2.3.0 をインストールしてください。") from exc

        self.connection = UnitreeWebRTCConnection(WebRTCConnectionMethod.LocalSTA, ip=self.ip, aes_128_key=self.aes_key)
        try:
            await asyncio.wait_for(self.connection.connect(), timeout=30)
            self.track = QueuedAudioTrack()
            self.connection.pc.addTrack(self.track)
            # 空のPCMを無音区間の末尾に並べ、送信開始可能になった時点を検出する。
            self.ready = self.track.enqueue_pcm(b"")
            self.warmup_deadline = time.monotonic() + 30
        except (Exception, asyncio.CancelledError):
            await self.close()
            raise

    async def play(self, wav_path: Path, expires_at: float | None = None) -> bool:
        duration = wav_duration(wav_path)
        await self.start()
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
                await connection.disconnect()


async def play_on_go2(wav_path: Path, *, robot_ip: str, aes_key: str | None = None) -> None:
    stream = Go2AudioStream(robot_ip, aes_key)
    try:
        await stream.play(wav_path)
        # 末尾の音声がスピーカーに届く時間を確保する。
        await asyncio.sleep(1)
    finally:
        await stream.close()


async def speak_text(text: str, *, robot_ip: str, aes_key: str | None = None,
                     dictionary: Path = DEFAULT_DICTIONARY, voice: Path = DEFAULT_VOICE,
                     stream: Go2AudioStream | None = None, expires_at: float | None = None) -> bool:
    with TemporaryDirectory(prefix="go2-speaker-") as directory:
        wav = Path(directory) / "speech.wav"
        synthesis = asyncio.create_task(asyncio.to_thread(synthesize_japanese, text, wav, dictionary, voice))
        try:
            await asyncio.shield(synthesis)
        except asyncio.CancelledError:
            # 合成プロセスがWAVの使用を終えてから一時ディレクトリを削除する。
            await asyncio.gather(synthesis, return_exceptions=True)
            raise
        if stream is not None:
            return await stream.play(wav, expires_at)
        await play_on_go2(wav, robot_ip=robot_ip, aes_key=aes_key)
        return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="読み上げる日本語。省略時はテスト文を使用")
    source.add_argument("--wav", type=Path, help="外部PCで用意したPCM WAV")
    parser.add_argument("--ip", help="Go2のIPv4アドレス（.env や環境変数 UNITREE_ROBOT_IP でも指定可）")
    parser.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY, help="Open JTalkの辞書ディレクトリ")
    parser.add_argument("--voice", type=Path, default=DEFAULT_VOICE, help="Open JTalkの .htsvoice ファイル")
    args = parser.parse_args(argv)

    message = DEFAULT_TEXT if args.text is None else " ".join(args.text.split())
    if not message or "\x00" in message:
        parser.error("--text には読み上げる文字列を指定してください。")

    try:
        env = read_env()
        robot_ip = args.ip if args.ip is not None else os.environ.get("UNITREE_ROBOT_IP") or env.get("UNITREE_ROBOT_IP")
        if not robot_ip:
            parser.error("実機に接続するには --ip または UNITREE_ROBOT_IP を指定してください。")
        robot_ip = str(IPv4Address(robot_ip))
        aes_key = os.environ.get("UNITREE_GO2_AES_KEY") or env.get("UNITREE_GO2_AES_KEY") or None
        if args.wav is not None:
            asyncio.run(play_on_go2(args.wav, robot_ip=robot_ip, aes_key=aes_key))
        else:
            asyncio.run(speak_text(message, robot_ip=robot_ip, aes_key=aes_key,
                                   dictionary=args.dictionary, voice=args.voice))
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
