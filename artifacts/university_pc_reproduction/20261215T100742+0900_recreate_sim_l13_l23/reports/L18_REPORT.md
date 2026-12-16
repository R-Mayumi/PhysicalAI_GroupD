# L18 Native施工・検収

更新: 2026-12-15T10:53:18.930106+09:00

判定: **FAIL**

事前固定planは独立3運動試行＋拒否1試行、≥2/3完了。candidateのsource/scriptを事前/事後sha256照合。初回で実LLM FORWARD_050→原本ActionRequest→独立admission→固定r1_drive.py→実状態feedbackが接続したが、固定技能がFINAL X BELOW TARGETでexit1。

最終ΔX0.499826m（下限より0.000174m=0.174mm不足）、最大traceΔX0.520317651m、最大横偏差0.053512483m、正入力4.520010866秒、終端最大水平速度0.001222886m/s、実立位・物理停止true、終端gap0.001377669秒。TARGET_REACHED後、neutral/standに移る間の後退で最終下限を下回った。1試行で制御・推定・数値積分・schedulingのどれが根因かは分離できない。GPU遅延を根因と断定しない。

ActionResultはFAILED、TASK_COMPLETE不成立。後続の運動trial-2/3はBLOCKEDとして中止し、合格までの再試行なし。技能/閾値/gain/Sceneの変更なし。独立safety-1はdispatch0・SCENE_CHANGED拒否・正常回収。運動1件＋拒否1件は全て終了し、namespace/UDP残留0。第四部総合はPARTIALのまま、現地閉ループ検収FAIL、既知G04 FAIL維持。

証拠: evidence/L18/acceptance-01/{trial_plan.json,campaign_result.json,trial-1,safety-1}/、failure-analysis-01/result.json。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
