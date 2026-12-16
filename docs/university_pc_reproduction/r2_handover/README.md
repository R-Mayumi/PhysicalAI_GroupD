# R2 引渡し資産

作成: 2026-12-16 JST。Go2実機未接続。R2の構築入力と操作・監査文書をまとめた。

| 依頼資産 | ファイル |
|---|---|
| `NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz` | [アーカイブ](../../../artifacts/university_pc_reproduction/R2_HANDOVER_20261216/NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz)（363,467,306 bytes、約346.6 MiB） |
| R2の再構築及び操作手順書 | [REBUILD_AND_OPERATE_R2.md](REBUILD_AND_OPERATE_R2.md) |
| 追加監査の要件別照合表 | [ADDITIONAL_AUDIT_REQUIREMENTS.md](ADDITIONAL_AUDIT_REQUIREMENTS.md) |
| `REQUIREMENT_COVERAGE.md` | [全40要件・原文・判定・証拠対応](REQUIREMENT_COVERAGE.md) |

４点をまとめたローカル引渡し先は [R2_HANDOVER_20261216](../../../artifacts/university_pc_reproduction/R2_HANDOVER_20261216/)。構造化された [REQUIREMENT_COVERAGE.json](REQUIREMENT_COVERAGE.json)、[SHA256SUMS](../../../artifacts/university_pc_reproduction/R2_HANDOVER_20261216/SHA256SUMS)、[来歴と検証記録](../../../artifacts/university_pc_reproduction/R2_HANDOVER_20261216/DELIVERY_MANIFEST.json)も添付した。

依頼の `NO1` は英字O、従来の構築資産名 `N01` は数字0である。今回のアーカイブは従来の封印済み `N01_RECREATE_NATIVE_INPUTS_R2.tar.gz` を照合し、**内容を変更せず依頼どおりの `NO1` 名で複製**した。SHA256は `f6e2d0a04d1030fb1eb4fcb021dbe72b81afe98f64dade0510c3ee599314b261`。GGUF本体は別途必要。新しい手順書と照合表はアーカイブの外に置いている。

文書の正本はこの `docs/` 配下、引渡し先には同じ文書のコピーを置いた。大容量アーカイブは既存の `.gitignore` 対象である `artifacts/university_pc_reproduction/` に保存する。Gitへの追加・pushは行わない。

**納品の整合確認とシステム全体の検収は区別する。** 第四部L18の距離不足、第五部Dの打切り、旧P02の事前記録不足を維持する。正式P04はRoyの別途明示承認待ち。N01本体およびR2全工程の現地検収は未実施である。

元の調査は[追加監査報告](../RECREATE_SIM_20261215_AUDIT.md)と[L13〜L23報告](../RECREATE_SIM_20261215_REPORT.md)を参照する。
