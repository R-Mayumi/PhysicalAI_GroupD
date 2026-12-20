"""One local G05 operator session. Browser display is read-only."""
import argparse
import asyncio
from datetime import datetime
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import traceback
import unicodedata
from uuid import uuid4
from urllib.request import urlopen

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from execution.dashboard import start
from execution import local_model

ROOT=Path(__file__).resolve().parent
HOME=Path.home()

def write(out,name,value):
    p=out/name
    temp=p.with_suffix(".tmp")
    temp.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2),encoding="utf-8")
    temp.replace(p)

from bridge import prepare,finish

def call_model(out,text,tools):
    return prepare(out,text)

def allowed(text,tool):
    value=re.sub(r"\s+","",unicodedata.normalize("NFKC",text).lower())
    value=value.rstrip("。.!！")
    if tool=="stop":
        return value in {"停止","止まって","停止してください","止まってください"}
    if tool=="forward_050":
        distance=r"(?:0\.50?(?:m|メートル)|50(?:cm|センチ(?:メートル)?))"
        return bool(re.fullmatch(r"(?:前方へ|前へ|前に)"+distance+r"(?:だけ)?(?:進んで|前進して)(?:ください)?",
                  value) or re.fullmatch(distance+r"(?:だけ)?前進して(?:ください)?",value))
    return False

async def tool_call(client,name):
    msg=await client.call_tool(name,{})
    if msg.is_error:
        raise RuntimeError(msg.content)
    return msg.structured_content or json.loads(msg.content[0].text)

async def wait_ready(out,proc):
    while not (out/"live.ready").exists():
        if proc.poll() is not None or (out/"monitor.abort").exists():
            raise RuntimeError("仮想実行条件が成立しませんでした。session.logを確認してください。")
        await asyncio.sleep(.1)

async def command(out,client,proc,text,tools,source="文字入力"):
    write(out,"interface.json",dict(text=text,tool=None,source=source))
    selected="stop" if allowed(text,"stop") else await asyncio.to_thread(call_model,out,text,tools)
    write(out,"interface.json",dict(text=text,tool=selected,source=source))
    if not allowed(text,selected):
        formal=json.loads((out/"formal.json").read_text()) if (out/"formal.json").exists() else {}
        result={"status":"NO_ACTION" if formal.get("reason")=="ALREADY_COMPLETED" else "REJECTED",
                "reason":formal.get("reason") or "UNSUPPORTED_OR_CANCELLED"}
    else:
        if selected=="forward_050":
            await wait_ready(out,proc)
        result=await tool_call(client,selected)
        write(out,"mcp-request.json",dict(tool=selected,result=result))
        if result["status"]=="PROPOSED":
            while True:
                result=await tool_call(client,"get_action_result")
                if result["status"]!="PENDING" or proc.poll() is not None:
                    break
                await asyncio.sleep(.15)
            if result["status"]=="PENDING":
                result={"status":"ABORTED","reason":"Supervisor exited without a measured terminal result"}
    if result.get("status")=="SUCCEEDED":
        while proc.poll() is None and not any((out/name).exists() for name in ("b02-a03-after.json","after-check.failed")):
            await asyncio.sleep(.1)
    formal = finish(out,result)
    if formal is not None:
        write(out,"physical-terminal.json",dict(action_result=result,formal=formal))
        (out/"stop.request").touch()
    write(out,"shown-result.json",result)
    with urlopen("http://127.0.0.1:8765/state") as response:
        state=json.load(response)
    if state["session_id"]!=out.name or state["action_result"]!=result:
        raise RuntimeError("Dashboard result differs from the MCP result")
    write(out,"dashboard-result.json",state)
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result

def speak_feedback(out, result):
    texts = {"SUCCEEDED":"目標を達成しました。", "REJECTED":"運動は実行しません。",
             "NO_ACTION":"追加の運動は実行しません。"}
    if (text := texts.get(result.get("status"))) is None:
        return
    wav = out/"feedback.wav"
    try:
        subprocess.run([str(Path(os.environ["DFRT_STANDARD_ROOT"])/"envs/go2_sim/bin/python"),"-B",
                        "-m","make_code.perception.src.tts","--text",text,
                        "--tts","open_jtalk","--output",str(wav)],
                       cwd=os.environ["DFRT_G03_ROOT"],check=True)
        import wave
        with wave.open(str(wav)) as audio:
            seconds=audio.getnframes()/audio.getframerate()
        subprocess.run([sys.executable,"-B",str(ROOT/"execution/play_demo_wav.py"),str(wav)],
                       check=True,timeout=seconds+6)
        outcome={"status":"DRAINED"}
    except (OSError,ValueError,EOFError,subprocess.SubprocessError) as exc:
        outcome={"status":"FAILED","error":str(exc)}
    write(out,"audio-feedback.json",outcome)


async def interactive(out,proc,args):
    params=StdioServerParameters(command=sys.executable,args=["-B",str(ROOT/"execution/mcp_server.py"),str(out)])
    async with stdio_client(params) as (read,write_stream):
        async with ClientSession(read,write_stream) as client:
            await client.initialize()
            tools=(await client.list_tools()).tools
            write(out,"mcp-tools.json",[t.model_dump(mode="json") for t in tools])
            if args.verify:
                await wait_ready(out,proc)
                result=await command(out,client,proc,"前に50センチ進んで。",tools)
                print("GUIと独立Observerの終端観測を記録しています。",flush=True)
                deadline=time.monotonic()+4
                while proc.poll() is None and time.monotonic()<deadline and not (out/"b02-a03-after.json").exists():
                    await asyncio.sleep(.1)
                return 0 if result["status"]=="SUCCEEDED" else 1
            while True:
                text=await asyncio.to_thread(input,'指示（前方へ0.5m / :tts / :new 新規タスク / q）> ')
                if text.strip().lower()=="q":
                    return 0
                if text.strip()==":new":
                    write(out,"operator-new-task.json",{"previous_session":out.name,"requested_at_monotonic_ns":time.monotonic_ns()})
                    return None
                if text.strip()==":tts" or text.startswith(":tts "):
                    path=(ROOT/"evidence/g05-command-open-jtalk.wav" if text.strip()==":tts" else Path(text[5:].strip())).resolve(strict=True)
                    if path!=ROOT/"evidence/g05-command-open-jtalk.wav":
                        print("このデモで生成したOpen JTalk WAVを指定してください。",flush=True)
                        continue
                    transcript=await asyncio.to_thread(subprocess.check_output,
                      [sys.executable,"-B",str(ROOT/"execution/transcribe_file.py"),str(path)],text=True)
                    record=json.loads(transcript)
                    write(out,"asr.json",record)
                    print(f"Whisper認識: {record['transcript']}",flush=True)
                    result=await command(out,client,proc,record["transcript"],tools,source="Open JTalk WAV → Whisper")
                    await asyncio.to_thread(speak_feedback,out,result)
                elif text.strip():
                    result=await command(out,client,proc,text,tools)
                    await asyncio.to_thread(speak_feedback,out,result)

def run_session(opts):
    out=ROOT/"runs"/("g05-"+uuid4().hex[:8])
    out.mkdir(mode=0o700)
    print(f"EVIDENCE={out}",flush=True)
    model_pid=None
    http=start(out)
    with (out/"session.log").open("w") as log:
        proc=subprocess.Popen([str(ROOT/"execution/start.sh"),str(out),"observe" if opts.observe else "action"],stdout=log,stderr=log)
        try:
            print("ブラウザ http://127.0.0.1:8765/　MuJoCoと仮想飼い主は別ウィンドウ。",flush=True)
            if opts.observe:
                while proc.poll() is None:
                    if input("観察モード。終了は q > ").strip().lower()=="q":
                        break
                status=0
            else:
                model_pid=local_model.start()
                status=asyncio.run(interactive(out,proc,opts))
        except (KeyboardInterrupt,EOFError):
            status=130
        except Exception as exc:
            traceback.print_exception(exc)
            status=1
        finally:
            (out/"stop.request").touch()
            child=proc.wait()
            (out/"outer.exit").write_text(f"{child}\n")
            http.shutdown()
            http.server_close()
            local_model.stop(model_pid)
    if status is None and child == 0:
        return None
    return status or child


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true",help="独立セッションで既存固定技能1件を検収")
    parser.add_argument("--observe",action="store_true",help="立位・状態・仮想UWBを読み取り専用で表示")
    opts=parser.parse_args()
    if opts.observe and opts.verify: parser.error("--observe and --verify are exclusive")
    while (status := run_session(opts)) is None:
        pass
    return status


if __name__=="__main__":
    signal.signal(signal.SIGINT,signal.default_int_handler)
    raise SystemExit(main())
