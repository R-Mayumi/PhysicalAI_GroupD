"""Read-only and stop-request check with all runtime entry points absent."""
import asyncio,json,sys
from pathlib import Path
from uuid import uuid4
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

root=Path(__file__).resolve().parents[1]
out=root/"runs"/("g05-no-runtime-"+uuid4().hex[:8])
out.mkdir()
params=StdioServerParameters(command=sys.executable,args=[str(root/"execution/mcp_server.py"),str(out)])

def payload(result):
    if result.is_error:
        raise RuntimeError(result.content)
    return result.structured_content or json.loads(result.content[0].text)

async def validate():
    async with stdio_client(params) as (r,w):
        async with ClientSession(r,w) as client:
            await client.initialize()
            tools=await client.list_tools()
            print(json.dumps({"tools":[t.name for t in tools.tools],"session":out.name}))
            forward=payload(await client.call_tool("forward_050",{}))
            assert forward["reason"]=="SIMULATION_NOT_READY" and not (out/"proposal.json").exists()
            print(json.dumps(forward))
            stop=payload(await client.call_tool("stop",{}))
            assert stop=={"status":"STOP_REQUESTED","physical_stop_confirmed":None}
            assert (out/"stop.request").is_file()
            print(json.dumps(stop))
asyncio.run(validate())
