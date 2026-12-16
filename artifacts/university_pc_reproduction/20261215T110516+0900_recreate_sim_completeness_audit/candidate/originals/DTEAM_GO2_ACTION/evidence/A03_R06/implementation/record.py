"""Run the original recorder with cooperative single-owner ROS shutdown."""
from pathlib import Path
import builtins
import runpy
import signal
import sys
import time
import rclpy
from rclpy.signals import SignalHandlerOptions

original=Path(sys.argv.pop(1))
original_init=rclpy.init
original_spin=rclpy.spin_once
original_shutdown=rclpy.shutdown
stopping=False
closed=False

class RecorderStopped(Exception):
    pass

def stop(*_):
    global stopping
    stopping=True

def init(**kwargs):
    original_init(signal_handler_options=SignalHandlerOptions.NO,**kwargs)
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)

def spin(*args,**kwargs):
    if stopping:
        raise RecorderStopped
    original_spin(*args,**kwargs)

def shutdown(**kwargs):
    global closed
    original_shutdown(**kwargs)
    closed=not rclpy.ok()

rclpy.init=init
rclpy.spin_once=spin
rclpy.shutdown=shutdown
def recorder_open(path,*args,**kwargs):
    # Expose each real measurement as recorded, without changing clocks or timestamps.
    if Path(path)==Path(sys.argv[1]):
        kwargs["buffering"]=1
    return builtins.open(path,*args,**kwargs)

try:
    runpy.run_path(str(original),init_globals={"open":recorder_open},run_name="__main__")
except RecorderStopped:
    if not closed:
        raise RuntimeError("Recorder Context did not close")
    print(f"RECORDER COOPERATIVE STOP: stream flushed; Context closed; monotonic={time.monotonic()}",flush=True)
