# Recreate SIM 追加監査：調査漏れと補修

更新: 2026-12-15 JST。L13〜L23の施工手順40項目を、原本・ソース・実行ログと照合した。**前回は通常入口の実行・停止とHTTP異常系の確認が不足していた。4つの不備を再現して新規コピーで修正し、P02の不足集計も補った。** 前回の「引渡しPASS」は、この監査の限定を付けて読む必要がある。

元の封印済み成果物・原本・運動ログは変更していない。監査作業先は`artifacts/university_pc_reproduction/20261215T110516+0900_recreate_sim_completeness_audit`、補修した作業コピーは同作業先の`candidate/`。Go2接続、Simulator/Controller起動、追加の運動試行は0件。

## 再現した不備と修正

| 項目 | 前回の不足・不備 | 今回の確認・修正 |
|---|---|---|
| 通常のSTOP | `isolation.json`だけを探し、第六部P02の`namespace.log`方式を見落としていた | 両形式を扱い、終了済み試行は対象外にした。P02形式は非運動fixtureで確認。P01の実行中STOPは約0.48秒でexit130・残留0、後続ケースなし |
| LLMのready判定 | 終了済みworkerでも`ready`が残ると選択できた | cleanup/doneに加え、所有PID・開始時刻を確認。実LLM稼働中は選択でき、終了後は拒否することを確認 |
| 異常HTTP本文 | 不正JSON、想定外JSON、HTTP503をerror文字列だけにして本文を失っていた | 本文とHTTP statusを保全。実loopback HTTPの障害fixtureで、不合格のままrawが残り、重複送信しないことを確認 |
| 80秒の総期限 | socketごとのtimeoutだけで、少量ずつ届く応答では総時間が延びた | worker内で総期限を設定。1秒の分割応答fixtureでは修正前2.253秒、修正後1.001秒でtimeout。固定80秒の実試験も80.0016秒で終了 |

障害fixtureは実LLMの成功証拠と分けて保存した。固定モデル、SYSTEM、OUTPUT_SCHEMA、temperature、seed、140token上限、thinking設定、技能、制御、gain、物理判定基準は変更していない。API bodyの一致は実装関数を使って照合した。

## 追加した検証

- 新規rootでVulkan版llama-serverと第四部専用観測器をソースから再buildし、版・リンクを確認。既設第三部の再buildや生成済みvenvのコピーはしていない。
- 通常入口`RECREATE_SIM.sh p01`から原本4ケースとA02 fixture群を実行。独立Subscriberの実結果18件、SUCCEEDED0、実技能0。STOPによる中断130は合格試行に数えていない。
- 通常入口から再buildした固定LLMを起動。実推論7.395秒、推論中STOPから約7.75秒で応答完了・server exit0・待受0。Simulatorは起動していない。
- 修正版可搬入力1680ファイルを再配置し、更新5ファイルの適用・入力manifest・「過去の測定PASSをコピーしない」ことを確認。N01本体での実build・ABI/GPU/性能検収は未実施。

## P02の既存ログから補えたこと・補えないこと

原本`wire_check.py`を保存済みPCAPへ適用し、readinessと同じ6.237秒窓でLowState5824件、LowCmd6237件を識別した。最大wire gapは約2.265/2.421 ms、窓終端の空白は約0.911/0.921 ms。CSVの終端からrecorder終了までの未復帰gapは**3.943 ms**、0.6秒超の完結gapは0件だった。再運動や時刻の補正はしていない。

一方、前回P02には独立した`fingerprints.pre`と**開始直前の時刻同期状態のsnapshotが不足**していた。事前native freezeとL13の第三部baselineはあるが、今回採った状態を過去の事前記録と呼ぶことはできない。CPUは同試行のmonitor窓前に採った平均値があり、窓に限定したCPU時系列はない。

現在はNTP有効・同期済み、timesyncd active/running、clocksourceはtscと読取り確認した。R2の今後のP02入口では、実行前後に64件の固定資産指紋とNTP/時計源を保存する。補助処理だけをmetadata-onlyで検証し、今回P02自体は再実行していない。したがって「前回P02の物理・静止基準PASS」と「事前記録が完全」は分けて扱う。

## 未実施・未解決として残すもの

| 項目 | 残す理由 |
|---|---|
| 第四部の後続運動2件 | 初回ΔX0.499826mでFAILとなり、指示どおり中止。調査漏れによる未実施ではない |
| 第五部Dの正常応答 | 固定140tokenで打切り。rawを修正せずFAILを保全 |
| 第六部正式P04/T01〜T03 | Royの別途明示承認なし。正式用path/freezeの最終整合も承認後の工程 |
| 前回P02の開始前情報 | 当時の個別記録は後から復元できない。次回の事前採取で対応 |
| R2でのP02実停止・認知/知覚全体の再検収 | 今回は運動を追加せず、入口・通信・marker・metadataの範囲で検証した |
| N01本体・ENV-09・第七部・実機安全 | N01現地検収、班承認/実担当統合、実機工程は別途必要 |

## 証拠と入口

全40項目の原文・判定・証拠位置は[要件別照合表（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T110516+0900_recreate_sim_completeness_audit/reports/REQUIREMENT_COVERAGE.md)。実HTTP、STOP、P02追加集計、再buildログは監査作業先の`evidence/`。R2の構築入力は`portable_r2_final/`と`N01_RECREATE_NATIVE_INPUTS_R2.tar.gz`に保存した。

補修後の通常入口は監査作業先の`candidate/RECREATE_SIM.sh`。初回成果物の入口は比較用として保全し、運用にはR2を参照する。[R2の操作入口（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T110516+0900_recreate_sim_completeness_audit/candidate/README.md)。運動試験、正式P04、実機安全の全面合格を意味する入口ではない。

最後に元のruntime10293件・evidence646件のmanifest一致、追加監査の所有process・推論portの残留0を確認した。実機接続・探索・指令、時刻/サービス変更、他者process停止、GitHub pushは行っていない。
