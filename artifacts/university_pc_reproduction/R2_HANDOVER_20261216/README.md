# R2 引渡し資産（2026-12-16 JST）

| 依頼資産 | ファイル |
|---|---|
| 構築入力tar | [NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz](NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz) |
| R2の再構築及び操作手順書 | [REBUILD_AND_OPERATE_R2.md](REBUILD_AND_OPERATE_R2.md) |
| 追加監査の要件別照合表 | [ADDITIONAL_AUDIT_REQUIREMENTS.md](ADDITIONAL_AUDIT_REQUIREMENTS.md) |
| 全40要件 | [REQUIREMENT_COVERAGE.md](REQUIREMENT_COVERAGE.md) |

[構造化照合表](REQUIREMENT_COVERAGE.json) / [来歴・検証](DELIVERY_MANIFEST.json) / [SHA256SUMS](SHA256SUMS)

アーカイブは363,467,306 bytes。依頼表記NO1（英字O）で、従来のN01（数字0）と同一バイト列を複製した。SHA256: `f6e2d0a04d1030fb1eb4fcb021dbe72b81afe98f64dade0510c3ee599314b261`。tarのトップはportable_r2_final/、構築入力1680ファイルとmanifestを含む。GGUF本体は含めず、新規手順書と照合表はこのフォルダに別添した。

文書は [docsの正本一覧](/home/scg-hp2/pyhai_go2_workspace/docs/university_pc_reproduction/r2_handover/README.md) と同じ内容。測定は2026-12-15、今回の作成は引渡し資産の整備と整合確認の範囲。Go2接続・Simulator起動・新しい物理検収は行っていない。L18 FAIL、L20 D打切り、旧P02事前記録不足、P04承認待ち・N01現地未検収を維持する。

このフォルダを作業ディレクトリにして受領整合を確認する:

```bash
sha256sum --strict -c SHA256SUMS
```

証拠への絶対リンクは元の大学PCを参照する。別PCには原始証拠を自動同梱しておらず、再構築時の合否は現地の新規証拠で判断する。
