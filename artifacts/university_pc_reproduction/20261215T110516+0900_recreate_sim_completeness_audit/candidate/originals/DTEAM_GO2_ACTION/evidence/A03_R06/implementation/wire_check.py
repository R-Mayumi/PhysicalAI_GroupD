"""Correlate the existing RTPS decoder with the standing observation window."""
import json,sys
from pathlib import Path
report=Path(sys.argv[1])
decoder=Path(sys.argv[2])
namespace=dict(__name__="rtps_decoder")
source=decoder.read_text()
exec(compile(source[:source.index("summary=")],str(decoder),"exec"),namespace)
streams,resets,topics=namespace["wire"](report/"dds.pcap")
obs=[json.loads(line) for line in (report/"readiness_trace.jsonl").read_text().splitlines()]
flows={}
limits=(obs[0]["observed_wall_ns"],obs[-1]["observed_wall_ns"]) if obs else None
for topic,rows in streams.items():
    in_window=[row for row in rows if limits and limits[0]<=row[1]<=limits[1]]
    unique=sorted({(row[2],row[3]) for row in in_window})
    real=[row[1] for row in in_window]
    gap=max(((b-a)/1e9 for a,b in zip(real,real[1:])),default=None)
    flows[topic]=dict(wire_records=len(real),writer_sequence_count=len(unique),max_wire_gap_s=gap,
                      first_edge_s=(real[0]-limits[0])/1e9 if real else None,
                      last_edge_s=(limits[1]-real[-1])/1e9 if real else None)
print(json.dumps(dict(window_wall_ns=limits,flows=flows,topics=topics,
    pcap_backsteps=[(k,(a-b)/1e9) for k,b,a in resets]),indent=2))
