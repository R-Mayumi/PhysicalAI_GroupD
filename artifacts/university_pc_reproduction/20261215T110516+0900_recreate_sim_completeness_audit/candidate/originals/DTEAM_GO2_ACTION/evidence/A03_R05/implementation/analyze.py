"""Offline clock and RTPS discovery/DATA analysis of unmodified intervals."""
import collections,csv,json,re,struct,sys
from pathlib import Path

root=Path(sys.argv[1])
original=Path(sys.argv[2])
def records(file):
    with file.open() as f: return list(csv.DictReader(f))
def stats(rows):
    deltas=[tuple(int(b[k])-int(a[k]) for k in ("monotonic_ns","realtime_ns","monotonic_raw_ns"))
            for a,b in zip(rows,rows[1:])]
    if not deltas:return {}
    entries=[dict(index=i+1,mono_s=m/1e9,wall_s=w/1e9,raw_s=r/1e9,relative_s=(w-m)/1e9)
             for i,(m,w,r) in enumerate(deltas) if abs(w-m)>50_000_000 or w<0]
    totals=list(map(sum,zip(*deltas)))
    return dict(samples=len(rows),mono_total_s=totals[0]/1e9,wall_total_s=totals[1]/1e9,raw_total_s=totals[2]/1e9,
                largest_sample_gap_s=max(x[0] for x in deltas)/1e9,
                raw_vs_mono_total_s=(totals[2]-totals[0])/1e9,relative_events=entries,
                absolute_wall_backward_count=sum(w<0 for _,w,_ in deltas),
                max_relative_decrease_s=min(w-m for m,w,_ in deltas)/1e9)

def udp(stream):
    header=stream.read(24)
    magic=header[:4]
    if magic==b"\xd4\xc3\xb2\xa1":endian,scale="<",1000
    elif magic==b"\x4d\x3c\xb2\xa1":endian,scale="<",1
    else:raise ValueError(f"unknown pcap {magic.hex()}")
    for index in range(10**8):
        h=stream.read(16)
        if not h:return
        sec,frac,n,_=struct.unpack(endian+"IIII",h)
        p=stream.read(n)
        if len(p)!=n: raise ValueError("truncated packet")
        if p[12:14]!=b"\x08\x00" or len(p)<42 or p[23]!=17:continue
        i=14+(p[14]&15)*4+8
        if p[i:i+4]==b"RTPS":yield index,sec*10**9+frac*scale,p[i:]

def parameters(buf,i,endian):
    while i+4<=len(buf):
        tag,n=struct.unpack_from(endian+"HH",buf,i)
        i+=4
        if tag==1:return i
        if i+n>len(buf):return len(buf)
        yield tag,buf[i:i+n]
        i+=(n+3)&~3

def wire(file):
    topics={}
    data=[]
    resets=[]
    prior=None
    with file.open("rb") as f:
        for k,t,p in udp(f):
            if prior is not None and t-prior[1]<-50_000_000:
                resets.append((k,prior[1],t))
            prior=k,t
            prefix=p[8:20]
            i=20
            while i+4<=len(p):
                typ,flag=p[i:i+2]
                e="<" if flag&1 else ">"
                n=struct.unpack_from(e+"H",p,i+2)[0]
                start=i+4
                stop=start+n if n else len(p)
                b=p[start:stop]
                if ((typ==0x15 and flag&4) or typ==0x16) and len(b)>=20:
                    writer=b[8:12]
                    seq=(struct.unpack_from(e+"iI",b,12)[0]<<32)+struct.unpack_from(e+"iI",b,12)[1]
                    payload=4+struct.unpack_from(e+"H",b,2)[0]
                    if flag&2:
                        while payload+4<=len(b):
                            tag,m=struct.unpack_from(e+"HH",b,payload)
                            payload+=4+(m+3 & ~3)
                            if tag==1:break
                    if typ==0x15 and writer in (bytes.fromhex("000003c2"),bytes.fromhex("000004c2")) and b[payload:payload+2] in (b"\0\x02",b"\0\x03"):
                        ep="<" if b[payload+1]==3 else ">"
                        pars=dict(parameters(b,payload+4,ep))
                        if 5 in pars and 0x5a in pars:
                            topic=pars[5][4:].split(b"\0")[0].decode(errors="replace")
                            topics[pars[0x5a][:16]]=topic
                    else:
                        data.append((k,t,prefix+writer,seq))
                i=stop
    selected={}
    for key in sorted(set(topics.values())&{"rt/dynamic_joint_states","rt/lowstate","rt/sportmodestate","rt/lowcmd"}):
        selected[key]=[(k,t,g.hex(),seq) for k,t,g,seq in data if topics.get(g)==key]
    return selected,resets,sorted(set(topics.values()))

summary={"idle":stats(records(root/"raw/idle_clocks.csv")),"trials":{}}
for run in sorted(original.glob("p02-*")):
    ready=[json.loads(x) for x in (run/"readiness_trace.jsonl").read_text().splitlines()]
    state=[float(x["time_monotonic"]) for x in records(run/"motion_trace.csv") if x["event"]=="STATE"]
    checks=[]
    for a,b in zip(ready,ready[1:]):
        w=b["observed_wall_ns"]-a["observed_wall_ns"]
        m=b["observed_mono_ns"]-a["observed_mono_ns"]
        if w-m < -50_000_000:
            checks.append(dict(real_before=a["observed_wall_ns"],real_after=b["observed_wall_ns"],
                               mono_before=a["observed_mono_ns"],mono_after=b["observed_mono_ns"],
                               wall_delta_s=w/1e9,relative_delta_s=(w-m)/1e9))
    streams,steps,topics=wire(run/"dds.pcap")
    ends=[]
    for event in checks:
        # Capture and observation calls use the same guest realtime clock.
        matches=[(k,b,a) for k,b,a in steps if abs((a-b)/1e9-event["relative_delta_s"]) < .10
                 and abs(a-event["real_after"])<150_000_000]
        for k,b,a in matches:
            counts={}
            for topic,rows in streams.items():
                before=[r for r in rows if r[0]<k and b-200_000_000<=r[1]<=b]
                after=[r for r in rows if r[0]>=k and a<=r[1]<=a+400_000_000]
                counts[topic]=dict(before_200ms=len(before),after_400ms=len(after),
                                   first_after_ms=(after[0][1]-a)/1e6 if after else None)
            ends.append(dict(packet=k,wall_step_s=(a-b)/1e9,flows=counts))
    summary["trials"][run.name]=dict(state_samples=len(state),
        completed_gaps_over_0_6_s=[(a,b,b-a) for a,b in zip(state,state[1:]) if b-a>.6],
        final_observation_age_s=ready[-1]["sample_age_s"] if ready else None,
        tail_from_last_csv_state_s=ready[-1]["observed_mono_ns"]/1e9-state[-1] if ready and state else None,
        wall_events=checks,wire_steps_s=[(k,(a-b)/1e9) for k,b,a in steps],
        topic_discovery=topics,wire_topic_samples={k:len(v) for k,v in streams.items()},correlated_wire=ends)
with (root/"raw/time_analysis_with_fragments.json").open("x") as f:json.dump(summary,f,indent=2)
print(json.dumps(summary,ensure_ascii=False))
