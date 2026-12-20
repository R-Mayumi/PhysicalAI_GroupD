"""Recognize a supplied TTS file through the original G04 speech path."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

g04=Path(os.environ["DFRT_G04_ROOT"])
python=Path(os.environ["DFRT_ASR_PYTHON"])
model=os.environ["DFRT_WHISPER_ROOT"]
source=Path(sys.argv[1]).resolve(strict=True)
start=time.monotonic()
payload=subprocess.run([str(python),"-B",str(g04/"mcp_go2/speech_input.py"),"--project-root",str(g04),
                        "--whisper-model",model,"--audio-file",str(source)],check=True,text=True,stdout=subprocess.PIPE)
print(json.dumps(dict(transcript=json.loads(payload.stdout)["text"],elapsed_s=time.monotonic()-start,
                      source="Open JTalk / G04 Whisper-small CPU INT8"),ensure_ascii=False))
