"""Summarize idle and isolated-run clock data without changing samples."""
import argparse,csv,json,struct
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("mode",choices=("idle","run"))
p.add_argument("paths",type=Path,nargs="+")
a=p.parse_args()
def timeline(rows):
 delta=[tuple(b-a for a,b in zip(x,y)) for x,y in zip(rows,rows[1:])]
 assert delta
 totals=list(map(sum,zip(*delta)))
 return dict(samples=len(rows),elapsed_s=[x/1e9 for x in totals],wall_negative_steps=sum(x[1]<0 for x in delta),
             mono_nonpositive_steps=sum(x[0]<=0 for x in delta),max_mono_gap_s=max(x[0] for x in delta)/1e9,
             max_relative_step_s=max(abs(w-m) for m,w,*_ in delta)/1e9)
if a.mode=="idle":
 result={}
 for file in a.paths:
    with file.open() as f: rows=list(csv.DictReader(f))
    result[file.name]=timeline([tuple(int(r[k]) for k in ("monotonic_ns","realtime_ns","monotonic_raw_ns")) for r in rows])
    result[file.name]["timex_states"]=sorted({(r["timex_return"],int(r["tick_us"]),float(r["freq_ppm"]),r["status"]) for r in rows})
 print(json.dumps(result,indent=2))
 raise SystemExit(0 if all(v["wall_negative_steps"]==v["mono_nonpositive_steps"]==0 and v["max_relative_step_s"]<.05 for v in result.values()) else 1)
r=a.paths[0]
def lines(n):
    f=r/n
    return f.read_text().splitlines() if f.is_file() else []
obs=[json.loads(x) for x in lines("readiness_trace.jsonl")]
clocks=timeline([(x["observed_mono_ns"],x["observed_wall_ns"]) for x in obs]) if len(obs)>1 else {}
with (r/"motion_trace.csv").open() as f: rows=list(csv.DictReader(f))
start=obs[0]["monotonic_ns"]/1e9 if obs else None
states=[float(x["time_monotonic"]) for x in rows if x["event"]=="STATE" and start is not None and float(x["time_monotonic"])>=start]
psteps=[]
with (r/"dds.pcap").open("rb") as f:
 header=f.read(24)
 assert header[:4]==b"\xd4\xc3\xb2\xa1"
 previous=None
 packet_count=0
 while h:=f.read(16):
    sec,us,count,_=struct.unpack("<4I",h)
    f.seek(count,1)
    timestamp=sec*1_000_000+us
    if previous is not None and timestamp<previous-50_000:
        psteps.append(dict(index=packet_count,delta_s=(timestamp-previous)/1e6))
    previous=timestamp
    packet_count+=1
result=dict(monitor_clocks=clocks,state_samples_in_monitor_window=len(states),
            largest_observed_state_gap_s=max((b-a for a,b in zip(states,states[1:])),default=None),
            max_readiness_age_s=max((o["sample_age_s"] for o in obs),default=None),
            packet_wall_backsteps=psteps,pcap_packets=packet_count)
print(json.dumps(result,indent=2))
raise SystemExit(0 if clocks and clocks["wall_negative_steps"]==0 and clocks["max_relative_step_s"]<.05 and not psteps else 1)
