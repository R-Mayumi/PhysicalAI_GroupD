# ACT_01 最終検収表

| 項目 | 判定 | 根拠 |
| --- | --- | --- |
| A02 非運動の契約・認可・結果 | PASS | 22要求、18結果の送受信原文一致。固定技能0。[A02原報告](../A02/A02_REPORT.md) |
| A03 Rev0.6 P01・静止P02 | PASS | P01はRev0.4を継承。P02は同期サービスを一時停止した条件で成立。[Rev0.6報告](../A03_R06/A03_R06_REPORT.md) |
| A03正式T01 | PASS | 正規要求、技能1回、運動基準、終端物理停止・立位、SUCCEEDED、独立受信と正常回収。[独立判定](../A03_R06/formal/a03-r06-t01-4290c79e/verification.json) |
| A03正式T02 | FAIL | 実行中の回廊監視が継続拒否。FAILEDおよび原文一致成立。G07・G08・G09、G12b・G12はFAIL。G10とG12a／c／dはPASS。[最終監査](../A03_R06/A03_ACCEPTANCE_MATRIX.md) |
| A03正式T03 | BLOCKED | 先行試行不成立。 |
| A03正式総合 | FAIL | 3回独立再現性未成立。A03の既存判定を維持。 |
| A04証拠整理 | 完了 | 13項目の既存原始証拠と検証範囲を整理。正式な異常系物理検収は未実施。[異常系証拠](A04_NEGATIVE_CASE_EVIDENCE.md) |
| A05構成・資料固定 | 完了 | 採用構成、呼出関係、凍結ハッシュ、制約、設計引渡しを確定。[固定資産台帳](RELEASE_ASSET_INVENTORY.md) |
| 異常時物理停止 | 未確認 | T02のstop_confirmedはnull。 |
| 同期復元後・他PC、連続技能、実機、担当ノード統合 | 未検証 | 検証対象と今回の適用範囲を分離。[既知制約](KNOWN_LIMITATIONS.md) |
| 第六部の成果区分 | **PARTIAL_VALIDATED** | 限定条件の単発正常経路、回廊継続拒否と不成立結果の伝達を実証。 |

[Rev0.6正式Gate原本](../A03_R06/A03_ACCEPTANCE_MATRIX.md) · [原文の再照合](EVIDENCE_RECHECK.log)
