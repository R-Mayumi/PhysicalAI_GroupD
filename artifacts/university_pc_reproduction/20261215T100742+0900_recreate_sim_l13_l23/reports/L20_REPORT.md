# L20 Native施工・検収

更新: 2026-12-15T10:53:18.930238+09:00

判定: **FAIL**

第五部EXTERNAL_ASSETS.tsvが求める第四部planner_interface.py SHA a4b8e1f34460c18f11a958ef5a15427c16479c1ca6215a00fe857c848e28e9cfと、受領/採用sourceの一致を照合。旧文書01079e0…と現施工文書e3ee5add…の版差を実行sourceの版差と取り違えない。元Windows workerの依存hashも一致。

原本4場面を新しい静止sessionで実行し、5件wire、World更新/失効4回、submit時鮮度19.62〜48.08ms、実LLM応答・原本evaluator exit0・回収を実測。ただし原本evaluatorはPlanner完了をassertしていない。A/B/CはFORWARD_050、Dはfinish=length（140token）、decision=null/UNFINISHED。DのJSON正常完了条件はFAILとして、Loop総合をFAILで報告する。連携/観測/回収はPASSと分離。

Bの中央hit0.425mやCの側方hitがあってもモデルは前進を提案した。未知の回廊を安全と推測する理由をrawのまま保全。欠測時の未完了出力も補正・隠蔽・再試行しない。推論結果時には観測が0.6秒で失効しており、鮮度を新規化しない。Guide/技能dispatch0、回避・運動安全は未成立。証拠: evidence/L20/scan-llm-01/とverified/、mailboxes/vulkan-02/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
