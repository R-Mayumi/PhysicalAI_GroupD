import ast,http.server,json,os,subprocess,sys,threading,time,urllib.request
from audit_ops import *
mode=sys.argv[1];out=ROOT/'evidence'/('http_total_deadline_'+mode);out.mkdir()
subprocess.run(['ip','link','set','lo','up'],check=True)
assert len(json.loads(subprocess.check_output(['ip','-j','link','show'])))==1
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        body=b'{"value":"slow drip fixture"}'
        self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers()
        try:
            for byte in body:
                self.wfile.write(bytes([byte]));self.wfile.flush();time.sleep(.08)
        except (BrokenPipeError,ConnectionResetError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
thread=threading.Thread(target=server.serve_forever,kwargs=dict(poll_interval=.05));thread.start();results=[]
try:
    for name,source in [('baseline',BASELINE/'scripts/llm_host.py'),('candidate',CANDIDATE/'scripts/llm_host.py')]:
        tree=ast.parse(source.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='http')
        scope=dict(urllib=urllib,json=json,uri='http://127.0.0.1:'+str(server.server_port),opener=urllib.request.build_opener(urllib.request.ProxyHandler({})))
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(source)+'::http','exec'),scope)
        start=time.monotonic();error=None
        try:value=scope['http']('/fixture',timeout=1)
        except TimeoutError as exc:error=str(exc)
        elapsed=time.monotonic()-start;results.append(dict(source=name,source_sha256=sha(source),one_second_budget_fixture=True,elapsed_s=elapsed,error=error,real_HTTP=True,LLM_inference=False))
        if name=='baseline':assert not error and elapsed>1.5
        elif mode=='after':assert error and .8<=elapsed<1.5
        else:assert not error and elapsed>1.5
finally:server.shutdown();server.server_close();thread.join(timeout=3)
(out/'result.json').write_text(json.dumps(dict(status='PASS' if mode=='after' else 'GAP_REPRODUCED',results=results,production_HTTP_timeout_remains_80=True,Simulator_started=False),indent=2));print(json.dumps(results))
