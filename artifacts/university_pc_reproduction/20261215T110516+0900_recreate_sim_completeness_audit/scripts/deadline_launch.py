from audit_ops import *
argv=['unshare','--user','--map-root-user','--mount','--net','--pid','--fork','--kill-child','--mount-proc','/usr/bin/python3','-B',ROOT/'scripts/http_total_deadline.py']
run('drip_budget_before',[*argv,'before'],timeout=20)
run('patch_deadline',['/usr/bin/python3','-B',ROOT/'scripts/patch_total_deadline.py'])
run('drip_budget_after',[*argv,'after'],timeout=20)
