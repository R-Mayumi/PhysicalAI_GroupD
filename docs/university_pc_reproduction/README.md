# 大学PC 第三〜六部 Native移植の入口

更新: 2026-12-16 JST

[R2の引渡し資産４点](r2_handover/README.md)：`NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz`、[R2再構築・操作手順書](r2_handover/REBUILD_AND_OPERATE_R2.md)、[追加監査の要件別照合表](r2_handover/ADDITIONAL_AUDIT_REQUIREMENTS.md)、[REQUIREMENT_COVERAGE.md](r2_handover/REQUIREMENT_COVERAGE.md)。文書とアーカイブをまとめた引渡し先、ハッシュ、未検証範囲も記載した。

[最新：調査漏れの追加監査・R2補修](RECREATE_SIM_20261215_AUDIT.md)。停止検出・stale ready・HTTP本文保全・総期限の4不備を修正し、通常入口から非運動P01と実LLMの実行/STOPを検証した。前回P02の事前記録不足は明記して残す。運用入口は監査作業先`artifacts/university_pc_reproduction/20261215T110516+0900_recreate_sim_completeness_audit/candidate/RECREATE_SIM.sh`。

[最新報告：Recreate SIM L13〜L23](RECREATE_SIM_20261215_REPORT.md)。共通基盤・固定LLM・観測・P01/P02は成立。第四部は最終ΔX0.499826mで不合格、後続運動を中止。第五部は欠測DのLLM応答が打切り。第六部正式P04は別途Roy承認待ち。

新規作業先は`artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23`。通常入口は同作業先の`RECREATE_SIM.sh`、詳細な再構築・操作は`REBUILD_AND_OPERATE.md`。Go2未接続で検証し、全processを回収済み。第三部の距離基準は新指示により開始位置基準ΔXで解決した。ENV-09は別の残件。

以下は12月13日時点の第三部記録。

更新: 2026-12-13 05:41 JST

立位・0.5 m前進/停止・再起動まで実動作を確認し、配布検収器は独立2回PASS。絶対世界XとΔXの基準確認、およびENV-09の班承認/実担当統合は未解決。

- [最新の移植・検収報告](UNIVERSITY_PC_REPRODUCTION_REPORT.md)
- [Loop別の状態・再開点](LOOP_STATUS.md)
- [現在の不足・確認事項](MISSING_ITEMS_AND_OPEN_QUESTIONS.md)
- [12月10日の原調査](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)

作業先: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02`。動作確認済みWorkspaceと通常起動/停止のコマンドは最新報告に記載。詳細な再構築手順は同作業先の`REBUILD_AND_OPERATE.md`。旧BとそのPython環境は保全したまま読取り利用している。
