"""Owned native llama-server plus local-only HTTP/file mailbox bridge. No ROS imports."""
import argparse,hashlib,json,os,re,signal,socket,subprocess,sys,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from ops import ROOT,COGNITIVE,clean_env

p=argparse.ArgumentParser();p.add_argument('--trial',default='vulkan-01');p.add_argument('--gpu-layers',default='99');p.add_argument('--seconds',type=int,default=7200);a=p.parse_args()
out=ROOT/'evidence/L15'/a.trial;out.mkdir()
mailbox=ROOT/'mailboxes'/a.trial;mailbox.mkdir()
source=ROOT/'workspaces/llama.cpp-59b716523f1ba73be12a9f0f51eb4c072b7fa523'
exe=source/'build-vulkan/bin/llama-server';model=ROOT/'downloads/Qwen3.5-4B-Q4_K_M.gguf'
assert json.loads((ROOT/'evidence/L15/preflight/model_verification.json').read_text())['status']=='PASS'
def utc():return datetime.now(timezone.utc).isoformat()
def start_ticks(pid):return Path(f'/proc/{pid}/stat').read_text().rsplit(') ',1)[1].split()[19]
def atomic(path,value):
    temporary=path.with_name(path.name+'.tmp');temporary.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')),encoding='utf-8');temporary.replace(path)
def event(kind,**kwargs):
    with (out/'worker_events.jsonl').open('a') as f:f.write(json.dumps(dict(utc=utc(),kind=kind,**kwargs),ensure_ascii=False)+'\n')
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
port=19677
with socket.socket() as check:check.bind(('127.0.0.1',port))
uri=f'http://127.0.0.1:{port}'
def http(path,body=None,timeout=5):
    # This dedicated native worker makes HTTP calls on its main thread.
    # A total deadline also bounds responses which keep sending small chunks.
    import signal
    assert signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0)
    previous=signal.getsignal(signal.SIGALRM)
    def expired(*_):raise TimeoutError(f'HTTP total deadline exceeded ({timeout}s)')
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,timeout)
    try:
        assert path.startswith('/') and not path.startswith('//')
        data=None if body is None else json.dumps(body,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        req=urllib.request.Request(uri+path,data=data,headers={'Content-Type':'application/json; charset=utf-8'})
        try:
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
        return value,raw.decode('utf-8')
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)
def body(q):
    return dict(model='l06-qwen',temperature=0,seed=42,max_tokens=140,cache_prompt=False,
      chat_template_kwargs=dict(enable_thinking=False),response_format=dict(type='json_schema',json_schema=dict(name='L06SkillDecision',strict=True,schema=q['schema'])),
      messages=[dict(role='system',content=q['system']),dict(role='user',content=json.dumps(q['input'],ensure_ascii=False,separators=(',',':')))])
def infer(q,stem):
    request=body(q);started=utc();begin=time.monotonic()
    (mailbox/(stem+'.started')).write_text(started)
    result=dict(request=request,started_utc=started,model='Qwen3.5-4B',quant='Q4_K_M',context=4096)
    try:
        response,raw=http('/v1/chat/completions',request,80)
        result.update(response=response,raw_http_body=raw)
        result.update(actual=response['choices'][0]['message']['content'],finish=response['choices'][0]['finish_reason'])
    except Exception as exc:
        result['error']=f'{type(exc).__name__}: {exc}'
        for key in ['raw_http_body','http_status']:
            if hasattr(exc,key):result[key]=getattr(exc,key)
    result.update(elapsed_s=time.monotonic()-begin,finished_utc=utc())
    atomic(mailbox/(stem+'.answer'),result);event('answer',id=stem,elapsed_s=result['elapsed_s'],finish=result.get('finish'),error=result.get('error'))
    return result
def process_request(request,handled):
    stem=request.stem
    if stem in handled:return 'already_handled'
    assert re.fullmatch(r'[A-Za-z0-9_.:-]{1,160}',stem),stem
    handled.add(stem)
    if (mailbox/(stem+'.answer')).exists() or (mailbox/(stem+'.started')).exists():
        event('preexisting_id_rejected',id=stem);return 'preexisting_rejected'
    try:
        q=json.loads(request.read_text(encoding='utf-8'))
        assert isinstance(q,dict) and set(q)=={'system','schema','input'},'INVALID_MAILBOX_FIELDS'
        infer(q,stem);return 'processed'
    except Exception as exc:
        (mailbox/(stem+'.started')).write_text(utc())
        atomic(mailbox/(stem+'.answer'),dict(error=f'INVALID_MAILBOX_REQUEST: {type(exc).__name__}: {exc}',elapsed_s=0,finished_utc=utc()))
        event('invalid_request',id=stem,error=str(exc));return 'invalid'
env=clean_env();env['LD_LIBRARY_PATH']=str(ROOT/'prefix/vulkan/usr/lib/x86_64-linux-gnu')
argv=[str(exe),'--model',str(model),'--host','127.0.0.1','--port',str(port),'--alias','l06-qwen','--ctx-size','4096','--threads','5','--n-gpu-layers',a.gpu_layers,'--parallel','1','--no-webui','--no-ui-mcp-proxy','--no-warmup','--reasoning-budget','0','--reasoning-format','deepseek']
argv+=['--log-verbosity','4']
stopping=False
def stop(*_):
    global stopping
    stopping=True
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
begin=time.monotonic();server=None
try:
    with (out/'server.stdout').open('x') as so,(out/'server.stderr').open('x') as se:
        server=subprocess.Popen(argv,env=env,stdout=so,stderr=se,start_new_session=True)
    atomic(out/'owned_server.json',dict(worker_pid=os.getpid(),worker_start_ticks=start_ticks(os.getpid()),server_pid=server.pid,server_start_ticks=start_ticks(server.pid),server_pgid=server.pid,argv=argv,port=port,model_sha256='25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c',exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
    deadline=time.monotonic()+100
    while True:
        assert server.poll() is None,('server exited',server.returncode)
        assert not stopping and time.monotonic()<deadline,'startup timeout'
        try:
            health,raw=http('/health',timeout=2)
            if health.get('status')=='ok':break
        except Exception:pass
        time.sleep(.2)
    atomic(out/'health.json',health)
    props,raw=http('/props');atomic(out/'props.json',props);atomic(mailbox/'props.json',props)
    (out/'loaded_maps.txt').write_text(Path(f'/proc/{server.pid}/maps').read_text())
    (out/'server_status.txt').write_text(Path(f'/proc/{server.pid}/status').read_text())
    atomic(out/'drm_memory.json',{str(p):p.read_text() for p in Path('/sys/class/drm').glob('card*/device/mem_info_*') if p.is_file()})
    event('healthy',load_seconds=time.monotonic()-begin)
    sys.path.insert(0,str(COGNITIVE/'l06'));from planner_interface import OUTPUT_SCHEMA,REGISTRY,SYSTEM,parse
    q=dict(system=SYSTEM,schema=OUTPUT_SCHEMA,input=dict(goal='前方へ0.5m移動して停止してください。',skills=REGISTRY,
      robot=dict(mode='OBSERVED_PARKED',valid=True),spatial_relation='この推論単体試験では移動回廊を観測していない。',
      validity=False,achievement=None,previous=dict(action_result=None,gate_denial=None),uncertainty='非運動の推論API検証。移動回廊は未確認。'))
    result=infer(q,'l15-native-probe')
    decision=parse(result['actual']);assert result['finish']=='stop' and result['elapsed_s']<=80
    message=result['response']['choices'][0]['message'];assert not message.get('reasoning_content') and not message.get('reasoning')
    atomic(out/'result.json',dict(status='PASS',load_seconds=time.monotonic()-begin-result['elapsed_s'],inference_seconds=result['elapsed_s'],decision=decision,finish=result['finish'],thinking_present=False,gpu_layers=int(a.gpu_layers),physical_dispatches=0))
    atomic(mailbox/'ready',dict(utc=utc(),worker_pid=os.getpid(),worker_start_ticks=start_ticks(os.getpid()),server_pid=server.pid,server_start_ticks=start_ticks(server.pid)));event('ready',mailbox=str(mailbox));print('READY '+str(mailbox),flush=True)
    handled={'l15-native-probe'};end=time.monotonic()+a.seconds
    while not stopping and time.monotonic()<end and not (mailbox/'done').exists():
        assert server.poll() is None,server.returncode
        for request in sorted(mailbox.glob('*.request')):
            process_request(request,handled)
        # Track actual host headroom; no changes to scheduling, services or clocks.
        with (out/'resources.jsonl').open('a') as f:
            status=Path(f'/proc/{server.pid}/status').read_text()
            f.write(json.dumps(dict(utc=utc(),server_status={k:v for k,v in (l.split(':',1) for l in status.splitlines() if ':' in l) if k in ['VmRSS','VmSize','Threads']},meminfo=Path('/proc/meminfo').read_text()))+'\n')
        time.sleep(.125)
finally:
    # Ready cannot remain usable after normal expiry or an error.
    (mailbox/'done').touch()
    if server is not None:
        if server.poll() is None:os.killpg(server.pid,signal.SIGTERM)
        try:code=server.wait(timeout=15)
        except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);code=server.wait(timeout=3)
        sockets=subprocess.check_output(['ss','-H','-lntp'],text=True)
        remaining=[l for l in sockets.splitlines() if f':{port} ' in l]
        atomic(out/'cleanup.json',dict(server_exit=code,server_pid=server.pid,server_proc_exists=Path(f'/proc/{server.pid}').exists(),port_listeners=remaining,status='PASS' if not remaining and not Path(f'/proc/{server.pid}').exists() and code!=-9 else 'FAIL'))
        event('stopped',server_exit=code)
