"""G05 registered simulation skill and result tools over local stdio."""
from pathlib import Path
import json
import os
import sys
from tempfile import NamedTemporaryFile

from mcp.server import MCPServer

out=Path(sys.argv[1]).resolve(strict=True)
assert out.parent==Path(__file__).resolve().parents[1]/"runs"
mcp=MCPServer("G05 isolated MuJoCo")

@mcp.tool()
def forward_050() -> dict[str, object]:
    """Move the virtual Go2 forward by exactly 0.50 m and finish in standing. No parameters."""
    if (out/"monitor.abort").exists() or (out/"stop.request").exists() or not (out/"live.ready").exists():
        return {"status":"REJECTED","reason":"SIMULATION_NOT_READY"}
    with NamedTemporaryFile(mode="w",dir=out,encoding="utf-8") as file:
        json.dump({"session_id":out.name,"skill_id":"FORWARD_050"},file)
        file.flush()
        try:
            os.link(file.name,out/"proposal.json")
        except FileExistsError:
            return {"status":"REJECTED","reason":"DUPLICATE_REQUEST_ID"}
    return {"status":"PROPOSED","request_id":out.name+":fixed"}

@mcp.tool()
def stop() -> dict[str, object]:
    """Close the simulation workload and request the existing supervised stop and cleanup."""
    (out/"stop.request").touch()
    return {"status":"STOP_REQUESTED","physical_stop_confirmed":None}

@mcp.tool()
def get_action_result() -> dict[str, object]:
    """Return the current session's measured final ActionResult, if available."""
    p=out/f"{out.name}.result.json"
    if p.exists():
        return json.loads(p.read_text())
    # The independent client may still be receiving the terminal ROS result.
    if (out/"client_request.json").exists() and not any(
        (out/name).exists() for name in ("client.exit","status.exit")
    ):
        return {"status":"PENDING"}
    for file in ("monitor.abort","client.exit","status.exit"):
        value=out/file
        if value.exists() and (reason:=value.read_text().strip()) not in ("","0"):
            return {"status":"ABORTED","reason":f"{file} {reason}","physical_stop_confirmed":None}
    return {"status":"PENDING"}

if __name__=="__main__":
    mcp.run(transport="stdio")
