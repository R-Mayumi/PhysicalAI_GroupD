"""既存SDKでAudioHubの拡声器APIへWAVを送る。ファイル登録APIは使わない。"""
import base64
import json
from pathlib import Path
import sys
import time


def connect_clients(net_if: str):
    sdk = Path(__file__).resolve().parents[3] / "vendor" / "unitree_sdk2_python"
    if sdk.is_dir() and str(sdk) not in sys.path:
        sys.path.insert(0, str(sdk))
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    from unitree_sdk2py.go2.vui.vui_client import VuiClient
    from unitree_sdk2py.rpc.client import Client

    class AudioHubClient(Client):
        def __init__(self):
            super().__init__("audiohub", False)

        def Init(self):
            for api_id in (4001, 4002, 4003):
                self._RegistApi(api_id, 0)

    ChannelFactoryInitialize(0, net_if)
    audio = AudioHubClient()
    vui = VuiClient()
    for client in (audio, vui):
        client.SetTimeout(3.0)
        client.Init()
    return audio, vui


def set_volume(vui, value: int) -> None:
    code = vui.SetVolume(value)
    if code != 0:
        raise RuntimeError(f"本体の音量を設定できません。応答コード：{code}")
    deadline = time.monotonic() + 2.0
    while True:
        code, actual = vui.GetVolume()
        if code == 0 and actual == value:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"音量が{value}に変わったことを確認できません。")
        time.sleep(0.1)


def play_wav(path: Path, *, net_if: str, volume: int | None = None) -> dict:
    # WAVの検証が終わるまで、本体の設定や拡声器モードを変更しない。
    from .go2_speaker import wav_duration
    duration = wav_duration(path)
    if not net_if:
        raise ValueError("DDSで送信するには--net-ifまたはGO2_NET_IFを指定してください。")
    if volume is not None and (type(volume) is not int or not 0 <= volume <= 10):
        raise ValueError("音量は0〜10で指定してください。")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    blocks = [encoded[offset:offset + 16384] for offset in range(0, len(encoded), 16384)]
    audio, vui = connect_clients(net_if)
    code, original_volume = vui.GetVolume()
    if code != 0 or type(original_volume) is not int or not 0 <= original_volume <= 10:
        raise RuntimeError(f"本体の音量を取得できません。応答コード：{code}")
    report = {"transport": "dds", "interface": net_if, "duration_seconds": duration,
              "volume_before": original_volume, "volume_during": original_volume,
              "blocks_sent": 0, "api_results": [], "file_upload_api_used": False,
              "audible_confirmation": "not_confirmed"}

    def call(api_id, parameter):
        code, data = audio._Call(api_id, json.dumps(parameter, ensure_ascii=True))
        report["api_results"].append({"api_id": api_id, "code": code})
        if code != 0:
            raise RuntimeError(f"AudioHubの音声送信に失敗しました。API：{api_id}、応答コード：{code}")
        return data

    enter_attempted = volume_attempted = False
    failure = None
    cleanup_errors = []
    try:
        if volume is not None and volume != original_volume:
            volume_attempted = True
            set_volume(vui, volume)
            report["volume_during"] = volume
        print(f"DDS音声送信：{net_if}、音量 {report['volume_during']}/10、{duration:.2f}秒", flush=True)
        if report["volume_during"] == 0:
            print("本体の音量は0です。聞き取り確認には--volume 3などを指定してください。", file=sys.stderr)
        enter_attempted = True
        call(4001, {})
        for index, block in enumerate(blocks, 1):
            call(4003, {"current_block_size": len(block), "block_content": block,
                        "current_block_index": index, "total_block_number": len(blocks)})
            report["blocks_sent"] += 1
        print("音声データを送信しました。本体での再生時間を待ちます。", flush=True)
        time.sleep(duration + 1.0)
    except BaseException as exc:
        failure = exc
    finally:
        if enter_attempted:
            try:
                call(4002, {})
                report["megaphone_exited"] = True
            except Exception as exc:
                cleanup_errors.append(str(exc))
        if volume_attempted:
            try:
                set_volume(vui, original_volume)
            except Exception as exc:
                cleanup_errors.append(str(exc))
        try:
            code, restored_volume = vui.GetVolume()
            report["volume_after"] = restored_volume if code == 0 else None
            if volume_attempted and (code != 0 or restored_volume != original_volume):
                cleanup_errors.append("本体の音量が元に戻ったことを確認できません。")
        except Exception as exc:
            report["volume_after"] = None
            cleanup_errors.append(f"復元後の音量取得に失敗しました。{exc}")
        if cleanup_errors:
            print("終了処理：" + " / ".join(cleanup_errors), file=sys.stderr)
    if failure is not None:
        raise failure
    if cleanup_errors:
        raise RuntimeError(" / ".join(cleanup_errors))
    report["status"] = "audiohub_requests_completed"
    return report
