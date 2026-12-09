"""既存のeSpeak NGを使う日本語WAV合成。Python標準ライブラリのみを使用する。"""
import ctypes
from ctypes.util import find_library
from pathlib import Path
import sys
import wave


def synthesize(text: str, output: Path) -> None:
    if not text.strip() or "\x00" in text:
        raise ValueError("読み上げる文字列が空、またはNUL文字を含んでいます。")
    library = find_library("espeak-ng")
    if library is None:
        raise RuntimeError("eSpeak NGの共有ライブラリが見つかりません。")
    engine = ctypes.CDLL(library)
    callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short),
                                    ctypes.c_int, ctypes.c_void_p)
    engine.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    engine.espeak_Initialize.restype = ctypes.c_int
    engine.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
    engine.espeak_SetVoiceByName.restype = ctypes.c_int
    engine.espeak_SetSynthCallback.argtypes = [callback_type]
    engine.espeak_SetSynthCallback.restype = None
    engine.espeak_Synth.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint,
                                  ctypes.c_int, ctypes.c_uint, ctypes.c_uint,
                                  ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p]
    engine.espeak_Synth.restype = ctypes.c_int
    engine.espeak_Terminate.argtypes = []
    engine.espeak_Terminate.restype = ctypes.c_int
    chunks = []

    @callback_type
    def collect(samples, count, events):
        if samples and count > 0:
            chunks.append(ctypes.string_at(samples, count * ctypes.sizeof(ctypes.c_short)))
        return 0

    # 合成専用の同期モードで、PCのオーディオ出力は使用しない。
    rate = engine.espeak_Initialize(2, 0, None, 0)
    if rate <= 0:
        raise RuntimeError("eSpeak NGを初期化できません。音声データの配置を確認してください。")
    try:
        if engine.espeak_SetVoiceByName(b"ja") != 0:
            raise RuntimeError("既存のeSpeak NGに日本語音声がありません。")
        engine.espeak_SetSynthCallback(collect)
        payload = (text + "\x00").encode("utf-8")
        if engine.espeak_Synth(payload, len(payload), 0, 1, 0, 1, None, None) != 0:
            raise RuntimeError("eSpeak NGによる日本語音声の合成に失敗しました。")
    finally:
        engine.espeak_Terminate()
    if not chunks:
        raise RuntimeError("eSpeak NGが空の音声を返しました。")
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"".join(chunks))


if __name__ == "__main__":
    try:
        synthesize(sys.stdin.buffer.read().decode("utf-8"), Path(sys.argv[1]))
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
