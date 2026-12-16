# Recreate SIM 大学PC Native検収

更新: 2026-12-15T10:53:18.930465+09:00

L13〜L23の施工・実測・引渡しを実施。共通基盤、固定LLM、観測、非運動P01、静止P02はPASS。第四部閉ループはΔX0.499826mでFAIL、後続運動2件は中止。第五部は4場面連携成立、欠測DのLLMが140tokenで未完了のためFAIL。第六部正式P04はRoy承認待ちBLOCKED。全機能PASSとはしていない。

- [Loop一覧](LOOP_STATUS.md)、[再構築・操作](REBUILD_AND_OPERATE.md)、[正式P04前提](reports/P04_READINESS.json)
- 詳細はreports/L13_REPORT.md〜L23_REPORT.md、原始証拠はevidence/Lxx/、コマンド索引はevidence/commands.jsonl。
- 受領原本originals/、別Nativeコピーworkspaces/、互換差分patches/。既設第三部は読取り参照。
- N01再構築資産はportable/とportable/MANIFEST.sha256。GGUF本体は別取得、既存B venvを移植しない。

唯一の通常入口:

```bash
bash RECREATE_SIM.sh status
```

静止/非dispatch操作はREBUILD_AND_OPERATE.md参照。Go2未接続、実機探索・指令なし。第三部の旧2試行は新指示の開始基準ΔXで再評価PASS、再走行なし。ENV-09は班承認・実担当ノード統合の証拠が必要。
