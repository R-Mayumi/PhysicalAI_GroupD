"""Owned lifecycle/logging fixes in the fresh copy; do not touch the sealed baseline."""
import difflib,json
from audit_ops import *
changes=[]
def edit(path,old,new):
    before=path.read_text();assert old in before,(path,old[:60]);after=before.replace(old,new)
    path.write_text(after)
    name=str(path.relative_to(CANDIDATE)).replace('/','__')+'.patch'
    (ROOT/'patches'/name).write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+str(path.relative_to(CANDIDATE)),tofile='b/'+str(path.relative_to(CANDIDATE)))))
    changes.append(dict(file=str(path.relative_to(CANDIDATE)),before=__import__('hashlib').sha256(before.encode()).hexdigest(),after=sha(path),patch='patches/'+name))

worker=CANDIDATE/'scripts/llm_host.py'
old='''    with opener.open(req,timeout=timeout) as response:
        raw=response.read();return json.loads(raw),raw.decode('utf-8')'''
new='''    try:
        with opener.open(req,timeout=timeout) as response:
            raw=response.read()
    except urllib.error.HTTPError as failure:
        raw=failure.read()
        failure.raw_http_body=raw.decode('utf-8',errors='replace')
        failure.http_status=failure.code
        raise
    try:
        value=json.loads(raw)
    except (ValueError,UnicodeError) as failure:
        failure.raw_http_body=raw.decode('utf-8',errors='replace')
        raise
    return value,raw.decode('utf-8')'''
edit(worker,old,new)
edit(worker,"        result.update(response=response,actual=response['choices'][0]['message']['content'],finish=response['choices'][0]['finish_reason'],raw_http_body=raw)\n    except Exception as exc:result['error']=f'{type(exc).__name__}: {exc}'",
"        result.update(response=response,raw_http_body=raw)\n        result.update(actual=response['choices'][0]['message']['content'],finish=response['choices'][0]['finish_reason'])\n    except Exception as exc:\n        result['error']=f'{type(exc).__name__}: {exc}'\n        for key in ['raw_http_body','http_status']:\n            if hasattr(exc,key):result[key]=getattr(exc,key)")
edit(worker,"def utc():return datetime.now(timezone.utc).isoformat()",'''def utc():return datetime.now(timezone.utc).isoformat()
def start_ticks(pid):return Path(f'/proc/{pid}/stat').read_text().rsplit(') ',1)[1].split()[19]''')
edit(worker,"worker_pid=os.getpid(),server_pid=server.pid,server_pgid=server.pid,argv=argv", "worker_pid=os.getpid(),worker_start_ticks=start_ticks(os.getpid()),server_pid=server.pid,server_start_ticks=start_ticks(server.pid),server_pgid=server.pid,argv=argv")
edit(worker,"dict(utc=utc(),worker_pid=os.getpid(),server_pid=server.pid)","dict(utc=utc(),worker_pid=os.getpid(),worker_start_ticks=start_ticks(os.getpid()),server_pid=server.pid,server_start_ticks=start_ticks(server.pid))")
edit(worker,"finally:\n    if server is not None:","finally:\n    # Ready cannot remain usable after normal expiry or an error.\n    (mailbox/'done').touch()\n    if server is not None:")

entry=CANDIDATE/'scripts/native_entry.py'
before=entry.read_text();old=before[before.index('def mailbox():'):before.index("if a.command=='status'")]
new='''def same_process(pid,start):
    try:
        process=Path('/proc')/str(int(pid))
        return process.stat().st_uid==os.getuid() and process.joinpath('stat').read_text().rsplit(') ',1)[1].split()[19]==str(start)
    except (OSError,ValueError,TypeError):return False
def mailbox():
    candidates=[]
    for directory in (ROOT/'mailboxes').iterdir():
        if not (directory/'ready').exists() or (directory/'done').exists():continue
        record=ROOT/'evidence/L15'/directory.name
        if (record/'cleanup.json').exists():continue
        try:
            ready=json.loads((directory/'ready').read_text())
            owner=json.loads((record/'owned_server.json').read_text())
            if all(ready[k]==owner[k] for k in ['worker_pid','worker_start_ticks','server_pid','server_start_ticks']) and all(
                same_process(ready[p],ready[t]) for p,t in [('worker_pid','worker_start_ticks'),('server_pid','server_start_ticks')]):candidates.append(directory)
        except (OSError,ValueError,KeyError,TypeError):continue
    assert len(candidates)==1,'Start this candidate LLM in another terminal; exactly one live owned ready mailbox required.'
    return candidates[0]
'''
edit(entry,old,new)
old='''    for d in (ROOT/'evidence').rglob('isolation.json'):
        if not (d.parent/'outer.exit').exists() and not (d.parent/'cleanup.json').exists():(d.parent/'stop.request').touch()'''
new='''    # Original Action P01/P02 supervisors publish namespace.log, rather than isolation.json.
    directories={p.parent for pattern in ['isolation.json','namespace.log'] for p in (ROOT/'evidence').rglob(pattern)}
    for directory in directories:
        if any((directory/name).exists() for name in ['outer.exit','cleanup.json','cleanup.exit','status.exit','exit_code','inner.exit']):continue
        (directory/'stop.request').touch()'''
edit(entry,old,new)
client=CANDIDATE/'workspaces/DTEAM_GO2_ACTION/evidence/A03_R04/implementation/client.py'
edit(client,"            def spin():\n                if stop_signal is not None:","            def spin():\n                if (a.out.parent/'stop.request').exists():\n                    raise TrialStop('PREFLIGHT_STOP_MARKER')\n                if stop_signal is not None:")
p01=CANDIDATE/'workspaces/DTEAM_GO2_ACTION/evidence/A03_R04/implementation/p01.sh'
edit(p01,'  mkdir "$target"','  [[ ! -e $out/stop.request ]] || exit 130\n  mkdir "$target"')
edit(p01,"    > \"$target/client.log\" 2>&1 || actual=$?\n  printf", "    > \"$target/client.log\" 2>&1 || actual=$?\n  [[ ! -e $out/stop.request ]] || exit 130\n  printf")
(ROOT/'evidence/candidate_lifecycle_logging_changes.json').write_text(json.dumps(changes,indent=2))
print('Patched only the new candidate; fixed model/prompt/schema/control/criteria unchanged.')
