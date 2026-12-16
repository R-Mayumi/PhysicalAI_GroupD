from pathlib import Path
import importlib.util,json,sys
s,r=map(Path,sys.argv[1:])
def obj(p):return json.loads(p.read_text())
def events(p):return [json.loads(l) for l in p.read_text().splitlines()]
expected={"normal":0,"discovery-timeout":21,"before-send":22,"response-timeout":23}
results={}
for name,wanted in expected.items():
 p=r/name
 state=obj(p/"client_lifecycle.json")
 assert int((p/"client.exit").read_text())==wanted==state["code"]
 assert state["context_before_shutdown"] and not state["context_after_shutdown"] and state["executor_shutdown"]
 if name!="discovery-timeout":
  assert int((p/"peer.exit").read_text())==0 and (p/"client_discovery.json").is_file()
  assert all(q["compatibility"]=="OK" and q["reliability"]=="RELIABLE" and q["durability"]=="VOLATILE" for q in events(p/"endpoint_qos.jsonl"))
 else:
  assert not (p/"client_discovery.json").exists()
 results[name]=state
q=r/"normal"
request=obj(q/"client_request.json")
rx=[x for x in events(q/"ACTION_REQUEST_TRACE.jsonl") if x.get("event")=="received"]
tx=events(q/"ACTION_RESULT_TRACE.jsonl")
result=events(q/"client_results.jsonl")
assert len(rx)==len(tx)==len(result)==1
assert request["raw"].encode()==rx[0]["raw"].encode()
assert tx[0]["raw"].encode()==result[0]["raw"].encode()
assert request["payload"]["request_id"]==result[0]["payload"]["request_id"]
assert result[0]["payload"]["status"]=="FAILED" and result[0]["payload"]["stop_confirmed"] is None
assert 0<=rx[0]["received_wall_ns"]-request["payload"]["timestamp_ns"]<=2_000_000_000
for name in ("before-send","discovery-timeout"):
 assert not (r/name/"client_request.json").exists()
 assert not events(r/name/"client_results.jsonl")
silent=r/"response-timeout"
assert len(events(silent/"peer_trace.jsonl"))==1 and not events(silent/"client_results.jsonl")
assert obj(silent/"client_request.json")["raw"]==events(silent/"peer_trace.jsonl")[0]["raw"]
audit=events(q/"DISPATCH_TRACE.jsonl")
assert len([x for x in audit if x.get("event")=="fixture_started" and x.get("physical_dispatch") is False])==1
assert not any(x.get("event")=="fixed_child_started" for x in audit)
spec=importlib.util.spec_from_file_location("capture",s/"tools/sim_acceptance.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
packets=m.capture(r/"dds.pcap")
assert packets["rtps"]>0 and not packets["drops"] and not packets["non_loopback"]
assert not (r/"remaining_udp.log").read_text() and not (r/"host_residual.log").read_text()
assert (r/"outer.exit").read_text().strip()=="0"
summary=dict(status="PASS",cases=results,request_byte_equal=True,result_byte_equal=True,
             request_id=request["payload"]["request_id"],fixture_result=result[0]["payload"],pcap=packets,
             fixed_skill_dispatches=0,physical_publishers=0,residual_udp=0,residual_processes=0)
with (r/"verification.json").open("x") as f:json.dump(summary,f,indent=2)
print(json.dumps(summary,ensure_ascii=False))
