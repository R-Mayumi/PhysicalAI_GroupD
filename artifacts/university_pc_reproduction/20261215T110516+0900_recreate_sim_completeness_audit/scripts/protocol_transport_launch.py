from audit_ops import *
for mode in ['baseline','patched']:
    run('http_'+mode,['unshare','--user','--map-root-user','--mount','--net','--pid','--fork','--kill-child','--mount-proc','/usr/bin/python3','-B',ROOT/'scripts/protocol_transport.py',mode],timeout=110)
