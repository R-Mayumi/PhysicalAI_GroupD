"""Check the separately started, loopback-only llama-server."""
import json
import os
import subprocess


def start():
    output = subprocess.check_output([os.environ.get("DFRT_CURL","curl"),"--noproxy","*",
        "--max-time","3","-fsS","http://127.0.0.1:19679/v1/models"])
    if not any(item["id"]=="qwen3.5-4b" for item in json.loads(output)["data"]):
        raise RuntimeError("Expected local llama-server model alias qwen3.5-4b")
    return None


def stop(_owned_process):
    """The independently started model belongs to the operator."""
