"""Consolidate live runs and replay evidence without rewriting their source records."""
import csv
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

root = Path(__file__).resolve().parents[1]
standard = Path.home() / "DTEAM_GO2_STANDARD"
sys.path.insert(0, str(standard / "tools"))
from sim_acceptance import capture

e = root / "evidence/L07"
primary = e / "raw" / sys.argv[1]
stop_session = e / "raw" / sys.argv[2]
replay = e / "raw" / "admission_replay"

def read(path):
    return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []

def write(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))

def text(path):
    return path.read_text().strip() if path.exists() else None

schema = json.loads((standard/"contracts/Go2_共通インターフェース.schema.json").read_text())
req_val = Draft202012Validator({**schema,"oneOf":[{"$ref":"#/$defs/ActionRequest"}]})
res_val = Draft202012Validator({**schema,"oneOf":[{"$ref":"#/$defs/ActionResult"}]})
cognitive, decisions, audit = [], [], []
for folder in (primary, stop_session):
    for run in sorted(p for p in folder.iterdir() if p.name.startswith(("trial-", "safety-"))):
        run_trace = read(run/"COGNITIVE_LOOP_TRACE.jsonl")
        gates = read(run/"SAFETY_GATE_TRACE.jsonl")
        cognitive.extend(x | {"wrapper_session":folder.name} for x in run_trace)
        decisions.extend(x | {"wrapper_session":folder.name,"evidence_type":"live"} for x in gates)
        rows = read(run/"monitor.jsonl")
        feedback = [x for x in rows if x["event"]=="inference_poll"]
        network = (run/"namespace.log").read_text().splitlines()
        profile = text(run/"profile.log")
        socket_residue = text(run/"remaining_udp.log")
        remaining_processes = (run/"remaining_processes.log").read_text().splitlines()
        packet = capture(run/"dds.pcap")
        with (run/"motion_trace.csv").open() as f:
            positive=sum(r["event"]=="INPUT" and float(r["ly"])>0 for r in csv.DictReader(f))
        paths = [x for x in run_trace if x["event"]=="action_execution"]
        motion = [x for x in run_trace if x["event"]=="measured_action_result"]
        for row in paths:
            req_val.validate(row["request"])
            assert any(g.get("event")=="pre_dispatch" and g["reason"]=="ACCEPTED" and
                       g["dispatched"] and g["request"]==row["request"] for g in gates)
        for row in motion:
            res_val.validate(row["result"])
            assert len(paths)==1 and row["result"]["request_id"]==paths[0]["request"]["request_id"]
        judgment=next((x for x in run_trace if x["event"]=="task_judgment"),None)
        if judgment and judgment["complete"]:
            turn=next(x for x in run_trace if x.get("case")=="A_feedback")
            assert len(motion)==1 and judgment["action_result"]==turn["payload"]["input"]["previous"]["action_result"]==motion[0]["result"]
            assert turn["decision"]["skill_id"]=="TASK_COMPLETE" and motion[0]["metrics"]["gate_results"]=={"ENV-06":True,"ENV-07":True}
        observations = [x for x in run_trace if x.get("case")=="A_initial"]
        audit.append(dict(wrapper_session=folder.name,run=run.name,profile=profile,namespace=network,
                          lo_only=len(network)==4 and all(x.split()[0]=="lo" for x in network[2:])
                          and network[0].split("=",1)[1]!=network[1].split("=",1)[1],
                          packet=packet,remaining_udp=socket_residue,remaining_processes=remaining_processes,
                          supervisor_exit=text(run/"status.exit"),outer_exit=text(run/"outer.exit"),
                          stopped=(run/"stop.request").exists(),
                          positive_forward_input_samples=positive,
                          sim_revisions=len({r["revision"] for r in feedback}),
                          ros_distinct_receive_times=len({r["ros_time_monotonic"] for r in feedback if r["ros_time_monotonic"] is not None}),
                          motion=motion[0] if motion else None, judgment=judgment,
                          decision=observations[0]["decision"] if observations else None,
                          screenshots=[p.name for p in sorted(run.glob("*.png"))]))
for row in read(replay/"SAFETY_GATE_TRACE.jsonl"):
    decisions.append(row | {"evidence_type":"admission_replay",
                            "production_source_parameter":row["source"],"source":"explicit_test_fixture"})
for row in read(replay/"replay_outcomes.jsonl"):
    decisions.append(row | {"evidence_type":"admission_replay","source":"explicit_test_fixture"})
for row in read(root/"evidence/L06/raw/interface_checks.jsonl"):
    decisions.append(row | {"evidence_type":"historical_L06_interface_reference"})
write(e/"COGNITIVE_LOOP_TRACE.jsonl", cognitive)
write(e/"SAFETY_GATE_TRACE.jsonl", decisions)
(e/"raw/trial_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n")
for d in audit:
    summary=(d["motion"] or {}).get("metrics",{})
    print(d["run"],d["outer_exit"],"task", (d["judgment"] or {}).get("complete"),
          "motion",(d["motion"] or {}).get("result"),"distance",summary.get("distance_x_m"),"lateral",summary.get("max_y_m"),
          "seconds",summary.get("forward_seconds"),"speed",summary.get("stop_max_horizontal_speed_m_s"),
          "frames",d["packet"]["frames"],"rtps",d["packet"]["rtps"],"drops",d["packet"]["drops"])
