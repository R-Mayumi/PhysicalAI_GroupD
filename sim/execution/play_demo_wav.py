"""Play a local synthesized clip and drain PulseAudio before reporting completion."""
import ctypes as ct
from pathlib import Path
import sys
import wave


class SampleSpec(ct.Structure):
    _fields_ = [("format", ct.c_int), ("rate", ct.c_uint32), ("channels", ct.c_uint8)]


def play(source):
    with wave.open(str(source)) as audio:
        if audio.getsampwidth() != 2:
            raise ValueError("The synthesized WAV must contain 16-bit PCM")
        spec = SampleSpec(3, audio.getframerate(), audio.getnchannels())
        samples = audio.readframes(audio.getnframes())
    pulse = ct.CDLL("libpulse-simple.so.0")
    error = ct.c_int()
    pulse.pa_simple_new.argtypes = [ct.c_char_p, ct.c_char_p, ct.c_int, ct.c_char_p,
                                    ct.c_char_p, ct.POINTER(SampleSpec), ct.c_void_p,
                                    ct.c_void_p, ct.POINTER(ct.c_int)]
    pulse.pa_simple_new.restype = ct.c_void_p
    pulse.pa_simple_write.argtypes = [ct.c_void_p, ct.c_char_p, ct.c_size_t, ct.POINTER(ct.c_int)]
    pulse.pa_simple_drain.argtypes = [ct.c_void_p, ct.POINTER(ct.c_int)]
    pulse.pa_simple_free.argtypes = [ct.c_void_p]
    pulse.pa_simple_free.restype = None
    connection = pulse.pa_simple_new(b"unix:/mnt/wslg/PulseServer", b"DF-RT G06", 1,
                                     b"RDPSink", b"TTS feedback", ct.byref(spec),
                                     None, None, ct.byref(error))
    if not connection:
        raise RuntimeError(f"PulseAudio connection failed ({error.value})")
    try:
        if pulse.pa_simple_write(connection, samples, len(samples), ct.byref(error)) < 0:
            raise RuntimeError(f"PulseAudio write failed ({error.value})")
        if pulse.pa_simple_drain(connection, ct.byref(error)) < 0:
            raise RuntimeError(f"PulseAudio drain failed ({error.value})")
    finally:
        pulse.pa_simple_free(connection)


if __name__ == "__main__":
    play(Path(sys.argv[1]))
