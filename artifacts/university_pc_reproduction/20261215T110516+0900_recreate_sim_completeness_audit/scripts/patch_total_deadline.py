import ast,difflib
from audit_ops import *
path=CANDIDATE/'scripts/llm_host.py';before=path.read_text();tree=ast.parse(before)
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='http')
lines=before.splitlines(True);existing=''.join(lines[node.lineno:node.end_lineno])
new='''    # This dedicated native worker makes HTTP calls on its main thread.
    # A total deadline also bounds responses which keep sending small chunks.
    import signal
    assert signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0)
    previous=signal.getsignal(signal.SIGALRM)
    def expired(*_):raise TimeoutError(f'HTTP total deadline exceeded ({timeout}s)')
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,timeout)
    try:
'''+''.join('    '+line if line.strip() else line for line in existing.splitlines(True))+'''    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)
'''
after=''.join(lines[:node.lineno])+new+''.join(lines[node.end_lineno:]);compile(after,str(path),'exec');path.write_text(after)
(ROOT/'patches/http_total_deadline.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/scripts/llm_host.py',tofile='b/scripts/llm_host.py')))
