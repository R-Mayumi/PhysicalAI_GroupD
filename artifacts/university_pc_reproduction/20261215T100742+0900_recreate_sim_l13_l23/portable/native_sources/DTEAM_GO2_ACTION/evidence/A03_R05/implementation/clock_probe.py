"""Read guest clocks only and record sampling jitter."""
import argparse,csv,time
from pathlib import Path
args=argparse.ArgumentParser()
args.add_argument("out",type=Path)
args.add_argument("seconds",type=float)
a=args.parse_args()
raw=getattr(time,"CLOCK_MONOTONIC_RAW",None)
with a.out.open("x",newline="") as file:
 w=csv.writer(file)
 w.writerow(("monotonic_ns","realtime_ns","monotonic_raw_ns","sampling_span_ns"))
 end=time.monotonic()+a.seconds
 while time.monotonic()<end:
    begin=time.monotonic_ns()
    wall=time.clock_gettime_ns(time.CLOCK_REALTIME)
    r=time.clock_gettime_ns(raw) if raw is not None else None
    mono=time.monotonic_ns()
    w.writerow(((begin+mono)//2,wall,r,mono-begin))
    time.sleep(.05)
