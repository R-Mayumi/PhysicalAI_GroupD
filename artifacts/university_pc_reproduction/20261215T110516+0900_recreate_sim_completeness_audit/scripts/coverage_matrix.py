import ast,json,re
from audit_ops import *
notes='''既設第三部/旧B venv実パスを確認。第三部は再buildしない。
3 ZIP/CRC/安全性、151原本、133採用元、公開6文書の照合。
CPU/RAM/ABI台帳とVulkan/GPU照会を対応。N02 binary SHAを現地期待値にしない。
新ΔX基準で旧2試行を再評価、旧判定保全、再運動なし、ENV09維持。
ROS/SDKのPython・NumPy分離を実import/mapsで確認。
user/PID/net分離、lo/外部routeなし。第4/6部XML解除、第5部XML指定。
契約19/19、2設定各5Topic10件。設定KEEP_LAST10とremote未知/depth0を区別。
EGL描画、process/socket回収。host推論との境界はshared mailbox。
固定rev/bytes/SHA一致、R2では正規GGUFのlink再利用。
R2の新rootでもNative Vulkan実行体をsourceから再build。Windows同一性の主張なし。
host127.0.0.1、固定CLI/profile、GPU33/33layer、ctx4096/thread5。
HTTP異常本文欠落と総期限を追加修正・実測。実LLM7.395秒、実HTTP80.0016秒timeout。
R2の新rootで原本観測C++のconfigure/build/ldd成功。
第四部固有scene/mesh原本一致。今回監査ではSimulator起動なし。
既存L16の有限/新鮮観測・実SDK受信・dispatch0/回収を参照。
通常入口は前回読取り操作だけ。今回P01と実LLMの入口/STOPを実測。P02 STOPはmarker fixtureまで。
終了済みready誤選択、HTTP異常本文欠落、総期限未設定を修正。重複/80秒/分割応答も実HTTP fixture。
拒否6/binding3、実LLM拒否、production admission12fixture。既知G04 FAILを維持。
事前plan/freeze、隔離/立位/鮮度/拒否は旧rootの現地証拠で確認。
初回FAIL後trial2/3中止、2/3未達。漏れではなく停止規則による未実施。
ΔX0.499826mでFAIL。停止/立位/他閾値成立。閾値/技能変更や再試行なし。
N02 PARTIAL/G04 FAILと現地結果を分離。拒否trial dispatch0。
専用PythonとROS ABIを分離、第五部はMuJoCo Python3.17。
既存1rayと専用7rayを区別。4場面/4画像/生値、原本XML保全。
独立ROS5件/契約、4更新4失効、欠測。Guide/技能0。
第五部依存SHAと採用planner/元worker一致。文書commit差と実装差を区別。
4場面実LLM/TTL/欠測を記録。D finish=length、原本evaluator exit0と応答FAILを分離。
A-Cの前進提案もraw保全、補正/dispatchなし。
契約/binding/auth/busy/duplicatesを保全。R2のAction差分は取消markerだけ。
通常入口から原本P01全4ケースとSTOP中断130を確認。中断を合格数に含めない。
通常入口A02 fixture実18結果、SUCCEEDED0/実技能0/物理Topic0/Simulator0。
専用fingerprints.preと同期状態の事前snapshotは不足。事前native freeze/L13 baselineは存在。R2は今後64指紋pre/afterを採取。
同一P02の5.172秒立位、XY/Z/回廊/鮮度/要求0/dispatch0/正常回収は実測PASS。R2で再走行なし。
同じ6.237秒窓のLowState/LowCmdと終端tail3.943msを追加集計。CPUは同試行の窓前平均値のみ。
元P02異常なし。閾値/時刻同期変更なし。監査はmetadata/通信試験だけ。
Roy承認なしP04 BLOCKED。今回監査や非運動PASSは承認ではない。
正式T01-T03は未実施。承認後の正式freeze/path整合も未完。
第六部正式の物理判定は未実施。第四部の停止観測で代替しない。
N02 T01 PASS/T02 FAIL/T03 BLOCKED、PARTIAL_VALIDATED/A03 FAILを保全。正式検収は承認後。
前回の引渡しPASSは入口検証不足だった。R2可搬資産/通常入口/追加証拠を整備。N01本体の検収は未実施。'''.splitlines()
special={
'L15.2':'追加確認済','L15.4':'不足発見→補修済','L16.1':'追加確認済',
'L17.1':'不足発見→補修済','L17.2':'不足発見→補修済','L18.2':'停止規則により中止','L18.3':'既知FAIL維持',
'L20.2':'連携済・D応答FAIL','L21.2':'追加確認済','L21.3':'追加確認済',
'L22.1':'過去の事前記録不足','L22.3':'追加集計・測定制限あり',
'L23.1':'承認待ち','L23.2':'意図した未実施','L23.3':'意図した未実施','L23.4':'基準機結果保全・正式未実施','L23.5':'不足発見→引渡し補修'}
rows=[]
for doc in sorted((BASELINE/'instructions').glob('L*.md')):
    loop=int(re.match(r'L(\d+)',doc.name)[1]);body=doc.read_text().split('## 共通施工規則')[0]
    for n,text in re.findall(r'^(\d+)\. (.+)$',body,re.M):
        key=f'L{loop}.{n}';report=BASELINE/'reports'/f'L{loop}_REPORT.md';raw=BASELINE/'evidence'/f'L{loop}'
        assert report.exists() and raw.is_dir()
        rows.append(dict(id=key,instruction=str(doc),requirement=text,status=special.get(key,'既存実測・照合済'),audit_note=notes[len(rows)],baseline_report=str(report),baseline_raw_evidence=str(raw)))
assert len(rows)==len(notes)==40
(ROOT/'reports/REQUIREMENT_COVERAGE.json').write_text(json.dumps(dict(instruction_steps=40,additional_motion_trials=0,rows=rows),ensure_ascii=False,indent=2))
(ROOT/'reports/REQUIREMENT_COVERAGE.md').write_text('# L13〜L23 施工40項目の照合\n\n原本手順を1項目ずつ対応。過去に採取していない事前情報を後付けの実測にしない。\n\n| 要件 | 監査結果 | 証拠と限界 |\n|---|---|---|\n'+''.join(f"| {r['id']} | {r['status']} | {r['audit_note']} |\n" for r in rows)+'\n各行の原文・証拠パスはREQUIREMENT_COVERAGE.json。共通規則は原本保全/独立コピー、試行選別なし、外部経路/実機/外部推論/サービス変更/Git pushなし、owned回収を横断照合。\n')
values=[];q=json.loads((BASELINE/'mailboxes/vulkan-02/l15-native-probe.answer').read_text())['request']
payload=dict(system=q['messages'][0]['content'],schema=q['response_format']['json_schema']['schema'],input=json.loads(q['messages'][1]['content']))
for path in [BASELINE/'scripts/llm_host.py',CANDIDATE/'scripts/llm_host.py']:
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='body');scope={'json':json}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path)+'::body','exec'),scope);values.append(scope['body'](payload))
assert values[0]==values[1]
(ROOT/'evidence/fixed_api_equivalence.json').write_text(json.dumps(dict(status='PASS',request_body_equal=True,unchanged=['SYSTEM','OUTPUT_SCHEMA','model','temperature','seed','max_tokens','cache_prompt','enable_thinking','strict_json_schema']),indent=2))
print('40 instruction steps mapped; exact fixed API body equality checked.')
