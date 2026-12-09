"""外部PCで日本語の文字列からPCM WAVを生成する。"""


import argparse
from array import array
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave


# perceptin_machida の src/go2_speaker.py から音声合成部分を移植。
# 参照コミット: 0877f3f9c3b3b2057726c8656d4f9e885aff6ae2


DEFAULT_DICTIONARY = Path("/var/lib/mecab/dic/open-jtalk/naist-jdic")
DEFAULT_VOICE = Path(
    "/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice"
)
LOCAL_OPEN_JTALK = Path(__file__).resolve().parents[1] / "data" / "open_jtalk"
DEFAULT_GAIN_DB = 6.0
PEAK_LIMIT = int(32767 * 10 ** (-1 / 20))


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
    text = " ".join(text.split())
    if not text or "\x00" in text:
        raise ValueError("読み上げる文字列が空、またはNUL文字を含んでいます。")
    selected = select_tts_engine(engine, dictionary, voice)
    print(f"日本語の音声合成：{selected}", file=sys.stderr, flush=True)
    if selected == "espeak":
        synthesize_espeak(text, output)
        return
    # Open JTalk 1.11の固定長バッファに、全角化した結果も収める。
    if len(text) > 300 or len(text.encode("utf-8")) > 1021:
        raise ValueError("Open JTalkで生成する文は300文字以内に分割してください。")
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


def apply_gain(path: Path, gain_db: float) -> None:
    """PCMの音量を変更し、ピークを -1 dBFS 以下に保つ。"""
    with wave.open(str(path), "rb") as audio:
        params = audio.getparams()
        if params.sampwidth != 2:
            raise ValueError("音量調整には16ビットPCM WAVが必要です。")
        samples = array("h", audio.readframes(params.nframes))
    if sys.byteorder == "big":
        samples.byteswap()
    peak = max(map(abs, samples), default=0)
    if peak == 0:
        return
    allowed_gain_db = 20 * math.log10(PEAK_LIMIT / peak)
    factor = 10 ** (min(gain_db, allowed_gain_db) / 20)
    adjusted = array("h", (round(sample * factor) for sample in samples))
    if sys.byteorder == "big":
        adjusted.byteswap()
    with wave.open(str(path), "wb") as audio:
        audio.setparams(params)
        audio.writeframes(adjusted.tobytes())


def save_speech(text: str, output: Path, *, engine: str = "auto",
                dictionary: Path = DEFAULT_DICTIONARY, voice: Path = DEFAULT_VOICE,
                gain_db: float = DEFAULT_GAIN_DB) -> float:
    """合成と検証に成功したPCM WAVを保存し、長さを秒で返す。"""
    if not math.isfinite(gain_db):
        raise ValueError("音量調整には有限のdB値を指定してください。")
    with TemporaryDirectory(dir=output.parent) as directory:
        temporary_wav = Path(directory) / "speech.wav"
        synthesize_japanese(text, temporary_wav, dictionary, voice, engine=engine)
        duration = wav_duration(temporary_wav)
        if gain_db != 0:
            apply_gain(temporary_wav, gain_db)
        temporary_wav.replace(output)
    return duration


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="読み上げる日本語")
    parser.add_argument("--output", type=Path, required=True, help="保存先のWAVファイル")
    parser.add_argument("--tts", choices=("auto", "open_jtalk", "espeak"), default="auto")
    parser.add_argument("--gain-db", type=float, default=DEFAULT_GAIN_DB,
                        help="WAVの音量調整（既定 +6 dB、0で調整なし）")
    parser.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY)
    parser.add_argument("--voice", type=Path, default=DEFAULT_VOICE)
    args = parser.parse_args(argv)

    try:
        duration = save_speech(args.text, args.output, engine=args.tts,
                               dictionary=args.dictionary, voice=args.voice, gain_db=args.gain_db)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"音声生成に失敗しました。{exc}", file=sys.stderr)
        return 1
    print(f"{args.output}（{duration:.2f}秒）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
