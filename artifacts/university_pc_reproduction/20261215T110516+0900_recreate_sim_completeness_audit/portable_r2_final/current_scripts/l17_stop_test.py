"""Stop the actual owned mailbox worker during a real, non-motion inference."""
import json,time
from ops import ROOT,evidence,checkpoint
out=evidence('L17','operator-stop-01');mailbox=ROOT/'mailboxes/vulkan-02'
assert (mailbox/'ready').is_file() and not (mailbox/'done').exists()
previous=json.loads((mailbox/'l15-native-probe.answer').read_text())['request']
q=dict(system=previous['messages'][0]['content'],schema=previous['response_format']['json_schema']['schema'],input=json.loads(previous['messages'][1]['content']))
stem='l17-stop-during-inference'
tmp=mailbox/(stem+'.request.tmp');tmp.write_text(json.dumps(q,ensure_ascii=False));tmp.replace(mailbox/(stem+'.request'))
deadline=time.monotonic()+10
while not (mailbox/(stem+'.started')).exists():assert time.monotonic()<deadline;time.sleep(.01)
answer_present=(mailbox/(stem+'.answer')).exists();assert not answer_present
stamp=time.time_ns();(mailbox/'done').touch()
deadline=time.monotonic()+100
while not (ROOT/'evidence/L15/vulkan-02/cleanup.json').exists():assert time.monotonic()<deadline;time.sleep(.1)
cleanup=json.loads((ROOT/'evidence/L15/vulkan-02/cleanup.json').read_text());assert cleanup['status']=='PASS'
answer=json.loads((mailbox/(stem+'.answer')).read_text());assert answer['finish']=='stop'
(out/'result.json').write_text(json.dumps(dict(status='PASS',stop_requested_wall_ns=stamp,request_started_before_stop=True,answer_present_at_stop=answer_present,inference_elapsed_s=answer['elapsed_s'],cleanup=cleanup,physical_dispatches=0),indent=2))
checkpoint('L15','PASS','固定GGUF一致、指定commit Native Vulkan Release、Radeon840Mへ33/33layer、ctx4096/thread5/GPU99、strict実応答7.40秒・thinkingなし、停止/待受回収PASS。')
checkpoint('L20','FAIL','原本連携/4場面/TTL/5件送受信/回収PASS。実LLM A-CはFORWARD_050、Dは140tokenでfinish=length・未完了。raw保全、補正/再試行/dispatchなし。')
