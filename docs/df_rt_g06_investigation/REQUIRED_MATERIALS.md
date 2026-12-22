# G06独立再現：追加提供が必要な資料

更新日：2026-12-22 JST。大学PCで第四部G06 Rev0.4を再現するために、追加で必要な資料をまとめる。

**最優先はB02観測SchemaとB03実行パッケージ。** この2組が未取得のため、文字／TTS入力からMuJoCoの前進・停止・実測結果までの通し検証が止まっている。今回の仮想再現に実機は不要。

## 1. 提供をお願いしたいもの

| 優先 | ファイル・フォルダ | 必要な理由・提供単位 |
|---|---|---|
| P0：通し実行 | **B02_INTERFACE.schema.json** | G06が読む観測データの契約。第三部の共通Action Schemaとは別ファイル。指定版の原本が必要 |
| P0：通し実行 | **B03固定版の配布フォルダ一式** | `gateway.py`、`nonmotion/src/`、`nonmotion/tests/` と参照依存。元のディレクトリ構造を保ったZIP等での提供を希望 |
| P0：講義版の計算 | **nl2fl_grid.ipynb**、**nl2fl_classroom.ipynb** | 許諾済みの原本2点。Grid4/6手、教室30手・16+14手を同じ地図と条件で再現するため |
| P2：提出映像の照合 | **G06_DEMO.mp4** | 393.836秒の提出映像。基準機の実演・終端・音声を独立確認するため。通し実行の準備には必須ではない |

## 2. B02/B03の配置関係

配布指示の既定構成は以下。実際の配布名が異なる場合は、元の構成と対応する版が分かる形で提供してほしい。

```text
DF_RT_BODY_INTERFACE/
└── B02_INTERFACE.schema.json

DF_RT_BODY_INTERFACE_B03/
├── gateway.py
├── L05/
│   └── implementation/
│       ├── controller_check.sh
│       ├── lifecycle.sh
│       ├── list_controllers.py
│       └── record.py
└── nonmotion/
    ├── src/
    └── tests/
```

これはG06から分かる最低限の参照関係で、B03全ファイルの一覧ではない。gateway等が読み込む追加依存も含め、**配布フォルダ全体と版・配布台帳**が必要である。

`L05/implementation/` の上記4補助ファイルは既存ACTION配布物で発見し、指定SHAと一致済み。4件単独の追加送付は不要だが、B03本体と組み合わせる正式版・配置の対応は確認したい。

## 3. 照合に用いる期待SHA-256

以下は固定G06資料が指定する値。受領ファイルをこの値と照合する。

```text
3fe426e2ebc66fbc84bc7e2403758bf40c489b2952862da124fbbe9fa74a4ea7  B02_INTERFACE.schema.json
49da273795d2a1c8fa2c9cbef76e848905b789516dc7dc47eae134babfca8c9b  gateway.py
182a28d741ca645f87f200f8f7f85326c9a69656d71657999ce9007d9803dc5f  nl2fl_grid.ipynb
8e32a2294daede6d08e7232c7ebf296c828065cdbfb4a151b0e81875eb60d527  nl2fl_classroom.ipynb
50c95d275984fbe3c729d586d9fe4750e25932c452e1b6e189bee46e8d5bcb3d  G06_DEMO.mp4
```

出典はG06 commit `93337e65da3ba821b9e4aaa48cdfdd139b0d281e` の
[依存台帳](https://github.com/R-Mayumi/PhysicalAI_GroupD/blob/93337e65da3ba821b9e4aaa48cdfdd139b0d281e/docs/DEPENDENCY_ASSETS.sha256)、
[依存関係・ノートブック指定](https://github.com/R-Mayumi/PhysicalAI_GroupD/blob/93337e65da3ba821b9e4aaa48cdfdd139b0d281e/docs/DEPENDENCIES.md)、
[映像指定](https://github.com/R-Mayumi/PhysicalAI_GroupD/blob/93337e65da3ba821b9e4aaa48cdfdd139b0d281e/docs/VIDEO.md)。

## 4. 既に揃っているもの

- 第三部 `DTEAM_GO2_STANDARD_Rev1.1.zip` と大学PCのNative環境。
- 指定SHAのQwen3.5-4B Q4_K_Mとローカル推論実行体。
- Whisper-smallの重み・config・tokenizer・語彙。元のinvestigateブランチから補完し、G04保存音声認識に成功済み。
- G03/G04の指定commitの参照コード、Open JTalkの実行ファイル・辞書・声。
- MCP環境、指定版ASR環境、形式計画環境。Native通知音は作業コピーで部品対応・検証済み。
- B03が参照する上記4補助スクリプト。

これらの再送や、APIキー・実設定の `.env` は必要ない。

## 5. 探索済み範囲と次の確認先

GitHub14ブランチ・PR・ローカルreflogを含む101commit、Linux側約12万ファイル、内包を含む80書庫位置、再接続した外部媒体593パスと7書庫を確認した。上記の主要不足品は探索範囲で未発見。

追加の `01_開発記録.zip`（MD2本・PPT7本）も本文・ノート・埋込みまで確認したが、不足5ファイルのSHA一致は0件。[開発記録の調査書](DEVELOPMENT_RECORDS_REPORT.md) に保存先の手掛かりと版の違いをまとめた。

外部媒体に大学SharePointへの参照があったが、匿名取得は403で共有内容は未確認。資料がここにあるかどうかも、読取り権限のある大学アカウントで確認する必要がある。共有URLや認証情報はGitへ記載していない。

資料が揃った後に、受領SHA・依存配置を照合し、講義版の計算と隔離MuJoCoの文字／TTS・禁止・重複・終了を新規に検証する。現時点の**大学PCのG06閉ループ判定はBLOCKED**。

## 6. 新しい開発記録から分かった探し方・参考資料

12/21全体MDは、N02実測の保存先を **`DTEAM_G06/Rev0.3/`** と記している。OneDrive等を探す際はこの名前が手掛かりになる。ただし具体的な共有URLや階層はない。同所に挙げられた報告・検収・時刻表のMD3点は公開G06の `docs/` で既取得であり、映像原本は引き続き不足している。

| 追加で所在確認したい参考資料 | 確認目的 |
|---|---|
| `DF-RT_Part07_Rev0.2.md` | 第七部PPTの評価表・根拠・正本の版。同梱PPTはファイル名Rev0.1／表紙Rev0.2 |
| 第二部Rev0.3の正本MD | 全体MDの参照版と、同梱PPT Rev0.2との要求・評価条件の対応 |
| `B05/evidence/BUSINESS_ACCEPTANCE.md` | 実機の読取り・SDK原文照合の原記録 |
| `B06/T01_RUN/REPORT.md`、`T01_MEASURED_FIELDS.json` | 実機の現地単発SITの測定原本 |

これらは報告・版照合の参考資料であり、現在の仮想G06を起動するB02/B03依存とは別。B05/B06の記録が見つかってもB02/B03の代用にはならない。今後の研究案 `WORLD_MODEL_COMPARISON.md`、`ALTERNATIVE_ARCHITECTURES.md` も参照されているが、現行再現の必須資料には加えない。

[詳細な不足品・不明点](MISSING_ITEMS_AND_OPEN_QUESTIONS.md) / [開発記録ZIPの最新調査](DEVELOPMENT_RECORDS_REPORT.md) / [外部媒体の調査](EXTERNAL_MEDIA_REPORT.md) / [公開用の要約証跡・差分](evidence/README.md)
