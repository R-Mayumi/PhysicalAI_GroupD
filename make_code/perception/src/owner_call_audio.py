"""Go2のAudioHubまたは外部PCで呼びかけ音声を再生する。"""

import asyncio
import base64
from contextlib import suppress
from ipaddress import IPv4Address
import json
import re
import shutil
import subprocess

from .tts import wav_duration


class Go2Speaker:
    """perceptin_machida のWebRTC AudioHub拡声器経路でWAVを送る。"""

    def __init__(self, ip, aes_key):
        self.ip = str(IPv4Address(ip))
        if aes_key and not re.fullmatch(r"[0-9a-fA-F]{32}", aes_key):
            raise ValueError("Go2のAES鍵は32桁の16進数で指定してください。")
        self.aes_key = aes_key or None
        self.connection = None

    async def start(self):
        if self.connection is not None:
            if self.connection.pc.connectionState not in {"failed", "closed", "disconnected"}:
                return
            await self.close()
        try:
            from unitree_webrtc_connect import (AesKeyRejectedError, AesKeyRequiredError,
                                                UnitreeWebRTCConnection, WebRTCConnectionMethod)
        except ImportError as exc:
            raise RuntimeError("Go2再生には unitree_webrtc_connect==2.3.0 が必要です。") from exc

        self.connection = UnitreeWebRTCConnection(WebRTCConnectionMethod.LocalSTA, ip=self.ip,
                                                 aes_128_key=self.aes_key)
        try:
            await asyncio.wait_for(self.connection.connect(), timeout=30)
        except (AesKeyRequiredError, AesKeyRejectedError):
            await self.close()
            raise RuntimeError("対象のGo2のAES鍵を UNITREE_GO2_AES_KEY に設定してください。") from None
        except (Exception, asyncio.CancelledError):
            await self.close()
            raise

    async def _request(self, topic, api_id, parameter=None):
        options = {"api_id": api_id}
        if parameter is not None:
            options["parameter"] = parameter
        response = await asyncio.wait_for(
            self.connection.datachannel.pub_sub.publish_request_new(topic, options), timeout=3,
        )
        data = response.get("data", {})
        code = data.get("header", {}).get("status", {}).get("code")
        if code != 0:
            raise RuntimeError(f"Go2の音声API {api_id} が失敗しました（応答 {code}）。")
        return data.get("data") or "{}"

    async def _audiohub(self, api_id, parameter):
        return await self._request("rt/api/audiohub/request", api_id, parameter)

    async def _volume(self):
        value = json.loads(await self._request("rt/api/vui/request", 1004)).get("volume")
        if type(value) is not int or not 0 <= value <= 10:
            raise RuntimeError("Go2の音量を取得できません。")
        return value

    async def _set_volume(self, volume):
        await self._request("rt/api/vui/request", 1003, {"volume": volume})
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 2
        while await self._volume() != volume:
            if loop.time() >= deadline:
                raise RuntimeError("Go2の音量変更を確認できません。")
            await asyncio.sleep(0.1)

    async def play(self, wav, still_far):
        duration = wav_duration(wav)
        encoded = base64.b64encode(wav.read_bytes()).decode("ascii")
        blocks = [encoded[i:i + 16384] for i in range(0, len(encoded), 16384)]
        await self.start()
        if not still_far():
            return False
        original_volume = await self._volume()
        try:
            if original_volume == 0:
                await self._set_volume(3)
            if not still_far():
                return False
            try:
                await self._audiohub(4001, {})
                for index, block in enumerate(blocks, 1):
                    if not still_far():
                        return False
                    await self._audiohub(4003, {"current_block_size": len(block),
                                               "block_content": block,
                                               "current_block_index": index,
                                               "total_block_number": len(blocks)})
                await asyncio.sleep(duration + 2)
            finally:
                await self._audiohub(4002, {})
        finally:
            if original_volume == 0:
                await self._set_volume(original_volume)
        return True

    async def close(self):
        if self.connection is not None:
            connection, self.connection = self.connection, None
            await asyncio.wait_for(connection.disconnect(), timeout=5)


def pc_audio_command(wav):
    for player in ("pw-play", "paplay", "aplay"):
        if executable := shutil.which(player):
            return [executable, str(wav)]
    powershell = shutil.which("powershell.exe")
    if powershell and shutil.which("wslpath"):
        windows_path = subprocess.run(["wslpath", "-w", str(wav.resolve())],
                                      check=True, capture_output=True, text=True, timeout=5).stdout.strip()
        quoted_path = windows_path.replace("'", "''")
        script = ("$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; "
                  f"(New-Object System.Media.SoundPlayer '{quoted_path}').PlaySync()")
        encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        return [powershell, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded]
    raise RuntimeError("PC再生には pw-play、paplay、aplay、またはWSLのPowerShell連携が必要です。")


async def play_on_pc(command):
    player = await asyncio.create_subprocess_exec(*command)
    try:
        code = await asyncio.wait_for(player.wait(), timeout=15)
    finally:
        if player.returncode is None:
            with suppress(ProcessLookupError):
                player.kill()
            await player.wait()
    if code != 0:
        raise RuntimeError(f"PCの音声再生が失敗しました（終了 {code}）。")
