"""Actual loopback HTTP faults through exact worker functions; no model or ROS starts."""
import ast,http.server,json,os,re,socket,subprocess,sys,threading,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from audit_ops import ROOT,BASELINE,CANDIDATE
mode=sys.argv[1];out=ROOT/'evidence'/('http_transport_'+mode);out.mkdir();mailbox=out/'mailbox';mailbox.mkdir()
subprocess.run(['ip','link','set','lo','up'],check=True)
links=json.loads(subprocess.check_output(['ip','-j','link','show']))
routes=json.loads(subprocess.check_output(['ip','-j','-4','route','show']))+json.loads(subprocess.check_output(['ip','-j','-6','route','show']))
assert [x['ifname'] for x in links]==['lo'] and not routes
(out/'isolation.json').write_text(json.dumps(dict(pid=os.getpid(),namespaces={n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']},links=links,routes=routes),indent=2))
request_count=[];received=[];release=threading.Event()
bodies=dict(bad_json=b'{"broken":',bad_shape=b'{"no_choices":true}',http_error=b'{"error":"HTTP503 fixture"}')
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        data=self.rfile.read(int(self.headers['Content-Length']));received.append(json.loads(data));request_count.append(server.mode)
        case=server.mode
        if case=='timeout':release.wait(90);return
        payload=bodies.get(case,json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content='{"skill_id":"WAIT","reason_summary":"protocol fixture","expected_effect":"no dispatch"}'))])).encode())
        self.send_response(503 if case=='http_error' else 200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(payload)));self.end_headers()
        try:self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
thread=threading.Thread(target=server.serve_forever,kwargs=dict(poll_interval=.05));thread.start()
source=BASELINE/'scripts/llm_host.py' if mode=='baseline' else CANDIDATE/'scripts/llm_host.py'
tree=ast.parse(source.read_text());names=['utc','atomic','event','http','body','infer','process_request']
functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
scope=dict(json=json,re=re,time=time,datetime=datetime,timezone=timezone,urllib=urllib,mailbox=mailbox,out=out,uri='http://127.0.0.1:'+str(server.server_port),opener=urllib.request.build_opener(urllib.request.ProxyHandler({})))
exec(compile(ast.Module(body=functions,type_ignores=[]),str(source)+'::exact_functions','exec'),scope)
q=json.loads((BASELINE/'mailboxes/vulkan-02/l15-native-probe.answer').read_text())['request']
q=dict(system=q['messages'][0]['content'],schema=q['response_format']['json_schema']['schema'],input=json.loads(q['messages'][1]['content']))
handled=set();results=[]
try:
    for case in ['bad_json','bad_shape','http_error']+(['normal','timeout'] if mode!='baseline' else []):
        server.mode=case;path=mailbox/(case+'.request');path.write_text(json.dumps(q,ensure_ascii=False))
        started=time.monotonic();assert scope['process_request'](path,handled)=='processed';elapsed=time.monotonic()-started
        answer=json.loads(path.with_suffix('.answer').read_text());raw=answer.get('raw_http_body')
        preserved=raw==bodies[case].decode() if case in bodies else None
        record=dict(case=case,elapsed_s=elapsed,error=answer.get('error'),finish=answer.get('finish'),raw_preserved=preserved,http_status=answer.get('http_status'),real_network=True,LLM_inference=False)
        count=len(request_count);assert scope['process_request'](path,handled)=='already_handled' and len(request_count)==count
        record['duplicate_reissued']=False;results.append(record)
        if mode!='baseline':
            if case in bodies:assert preserved and answer.get('error') and 'finish' not in answer
            if case=='http_error':assert answer['http_status']==503
            if case=='normal':assert answer['finish']=='stop'
            if case=='timeout':assert 79<=elapsed<90 and answer.get('error') and 'finish' not in answer
    assert not list(mailbox.glob('*.tmp'))
finally:
    release.set();server.shutdown();server.server_close();thread.join(timeout=3)
    sockets=subprocess.check_output(['ss','-H','-lntu'],text=True)
    (out/'cleanup.json').write_text(json.dumps(dict(listener_sockets=sockets,server_thread_alive=thread.is_alive(),status='PASS' if not sockets and not thread.is_alive() else 'FAIL'),indent=2))
    assert not sockets and not thread.is_alive()
(out/'received_http_requests.json').write_text(json.dumps(received,ensure_ascii=False,indent=2))
(out/'result.json').write_text(json.dumps(dict(mode=mode,status='GAPS_REPRODUCED' if mode=='baseline' else 'PASS',fixture_only=True,source_sha256=__import__('hashlib').sha256(source.read_bytes()).hexdigest(),results=results,real_80_second_timeout=mode!='baseline',Simulator_started=False),indent=2))
print(json.dumps(results,indent=2),flush=True)
