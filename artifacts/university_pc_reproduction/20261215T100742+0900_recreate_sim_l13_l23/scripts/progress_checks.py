import hashlib,importlib.util,json,sys
from pathlib import Path
from ops import ROOT,STANDARD,PERCEPTION,ACTION,checkpoint,evidence
def load(path):return json.loads(path.read_text())
def rows(path):return [json.loads(l) for l in path.read_text().splitlines()]
assert load(ROOT/'evidence/L14/native-01/cleanup.json')['status']=='PASS'
checkpoint('L14','PASS','原本契約19/19、DDS2設定各5Topic10/10、ABI実ロード・EGL描画・隔離/回収PASS。')
assert load(ROOT/'evidence/L16/observe-01/cleanup.json')['status']=='PASS'
assert load(ROOT/'evidence/L16/observe-01/result.json')['status']=='PASS'
checkpoint('L16','PASS','第四部専用C++観測器を独立build。固定l01 scene・実SDK LowState/Sport・有限/新鮮観測、正入力/dispatch0、回収PASS。')
assert load(ROOT/'evidence/L19/scan-01/cleanup.json')['status']=='PASS'
assert load(ROOT/'evidence/L19/scan-01/result.json')['status']=='PASS'
# Apply unchanged official semantics at the original independent receive timestamp.
spec=importlib.util.spec_from_file_location('official',STANDARD/'contracts/Go2_契約テスト.py');official=importlib.util.module_from_spec(spec);spec.loader.exec_module(official)
for row in rows(ROOT/'evidence/L19/scan-01/subscriber.jsonl'):
    assert official.check('DetectionResult',row['payload'],now_ns=row['receive_or_send_wall_ns'])
checkpoint('L19','PASS','原本4場面/7専用ray・画像4枚、実ROS5件の原文/Schema/意味一致、World更新/0.6秒失効4回、UNKNOWN、dispatch0、回収PASS。')
p01=load(ROOT/'evidence/L21/p01-02/verification.json');assert p01['status']=='PASS'
fixture,=[p for p in (ROOT/'evidence/L21').glob('fixture-*') if (p/'exit_code').is_file()]
assert (fixture/'exit_code').read_text().strip()=='0'
results=rows(fixture/'client_results.jsonl');assert results and all(x['payload']['status']!='SUCCEEDED' for x in results)
dispatch=rows(fixture/'DISPATCH_TRACE.jsonl');assert not any(x.get('physical_dispatch') is True or x.get('event')=='fixed_child_started' for x in dispatch)
(evidence('L21','summary')/'result.json').write_text(json.dumps(dict(status='PASS',p01=str(ROOT/'evidence/L21/p01-02'),fixture=str(fixture),published_results=len(results),actual_skill_dispatches=0,published_successes=0),indent=2))
checkpoint('L21','PASS','原本P01 4ケース＋原本A02 fixture/拒否群・原文/ID/QoS、実技能0/SUCCEEDED0、回収PASS。P04承認にはならない。')
