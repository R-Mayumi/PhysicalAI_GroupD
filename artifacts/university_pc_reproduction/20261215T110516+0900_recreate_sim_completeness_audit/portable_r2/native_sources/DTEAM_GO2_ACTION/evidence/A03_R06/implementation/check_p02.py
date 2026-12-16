import csv,json,re,sys
from pathlib import Path
from adapter import load_module
out,std=map(Path,sys.argv[1:])
def text(name):
 p=out/name
 return p.read_text(errors="replace") if p.is_file() else ""
def data(name):
 return json.loads(text(name)) if text(name) else None
checks={}
checks["launch_and_interfaces"]=(text("controllers.exit").strip()=="0" and "12 joints with finite state" in text("session.log")
                                and text("profile.log").strip()=="rmw_fastrtps_cpp 1 1 builtin-localhost")
wait=data("initial_wait.json")
checks["standing_wait"]=bool(wait and wait["pass_"] and wait["duration_s"]>=5 and wait["xy_drift_m"]<=.005
                             and wait["z_range_m"]<=.005 and wait["max_state_gap_s"]<=.6 and wait["stand_fsm"]=="fixed stand")
observations=[json.loads(line) for line in text("readiness_trace.jsonl").splitlines()]
checks["corridor_live"]=bool(wait and observations and all(x["observation_valid"] and x["corridor_clear"]
               and x["min_x_clearance_m"]>0 and x["sample_age_s"]<=.6 for x in observations))
adapter=data("adapter.ready")
discovery=data("client_discovery.json")
context=data("client_lifecycle.json")
checks["adapter_and_client_prepare"]=bool(adapter and adapter["executor"]=="physical" and discovery
                         and discovery["node"]=="act01_adapter" and context and context["executor_shutdown"]
                         and not context["context_after_shutdown"] and text("client.exit").strip()=="0")
inputs=[row for row in csv.DictReader(text("motion_trace.csv").splitlines()) if row["event"]=="INPUT"]
positive=sum(float(row["ly"])>0 for row in inputs)
checks["no_forward_or_request"]=bool(inputs) and positive==0 and not(any((out/name).exists() for name in (
    "client_request.json","ACTION_REQUEST_TRACE.jsonl","DISPATCH_TRACE.jsonl","evaluation")))
try:
 capture=load_module("fixed_capture",std/"tools/sim_acceptance.py").capture(out/"dds.pcap")
except Exception as exc:
 capture={"error":repr(exc)}
checks["isolated"]=(bool(capture.get("rtps")) and not capture.get("non_loopback") and capture.get("drops")==0
                    and "127.0.0.1/8 ::1/128" in text("namespace.log"))
checks["recovered"]=all((out/name).is_file() and not text(name) for name in ("host_trial_residual.log","remaining_udp.log")) and bool(
    re.search(r"^\s*1\s+0\s+",text("remaining_processes.log"),re.M))
checks["workload_completion"]=text("outer.exit").strip()=="0"
checks["normal_shutdown"]= (text("cleanup.exit").strip()=="0"
                             and "RECORDER COOPERATIVE STOP" in text("trace.log")
                             and not re.search(r"assert.*failed|process has died|Aborted",text("controller.log"),re.I)
                             and "forced=1" not in text("process_cleanup.log"))
report=dict(status="PASS" if all(checks.values()) else "FAIL",checks=checks,positive_input_count=positive,
            wait=wait,capture=capture,start_pose=observations[0]["pose"] if observations else None,
            min_clearance_m=min((row["min_x_clearance_m"] for row in observations),default=None))
with (out/"p02_verification.json").open("x") as f: json.dump(report,f,indent=2)
print(json.dumps(dict(status=report["status"],checks=checks,positive=positive),ensure_ascii=False))
raise SystemExit(0 if report["status"]=="PASS" else 1)
