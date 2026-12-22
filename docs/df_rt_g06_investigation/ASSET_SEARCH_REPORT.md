# 不足資産の徹底探索結果

2026-12-21 JST。Downloads、ローカル資産、GitHub全ブランチ・PR・履歴・配布面を再探索した。

保存・整合確認：2026-12-22 JST。以下のGitHub参照・実行結果は12月21日の探索時点の記録。

追記：再接続された外部媒体の探索を12月22日に完了した。[外部媒体探索と実行準備](EXTERNAL_MEDIA_REPORT.md) を参照。媒体の7書庫は探索済み書庫とSHA一致で、主要資産の新規実体は未発見。大学SharePointへの参照を発見したが、匿名取得403で共有先の中身は未確認。

**新たにWhisper-smallの不足を解消した。** 必要な補助ファイルは元の `investigate/sim-to-real` ブランチに存在した。前回はこれらを見落としており、「外部からモデル一式を受領する必要がある」という扱いを修正する。

一方、指定版のB02 Schema、B03 gateway、講義ノートブック2点、G06提出映像は、下記の探索範囲では未発見。外部媒体は探索途中で利用者が取り外したため、内容の再帰探索は未完了。クラウド上のOneDriveは未接続である。

## 1. 発見・復元できた資産

| 資産 | 所在・根拠 | 確認結果 |
|---|---|---|
| Whisper-smallのconfig・tokenizer・語彙・取得元記録 | `investigate/sim-to-real`、commit `2fd4e6d83fbc42dce3abdbb41a8ec2b5c812e11b` の `physical_ai/models/faster-whisper-small/` | 補助4ファイルを別領域へ復元。既存重みと組み合わせてモデル読込み・音声認識に成功 |
| Whisper-smallの既存重み | 現在の `physical_ai/models/faster-whisper-small/model.bin` | SHA-256 `3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671`。記録された上流revisionのLFS SHAと一致 |
| B03参照の補助4件 | DownloadsのRecreate_SIM内ACTION release、大学PC内の旧移植領域、Git内のACTION原本 | controller_check・lifecycle・list_controllers・recordは指定SHA一致。探索元を追加して再確認・回収済み |

復元したモデルディレクトリ：

```text
/home/scg-hp2/pyhai_go2_workspace/artifacts/df_rt_g06_investigation/20261221T174413+0900_asset_search/recovered/Whisper-small-CT2
```

モデルの重みは元ファイルへのsymlinkで、既存側は変更していない。補助ファイルは指定Git commitからコピーした。

取得元記録は [Systran/faster-whisper-small、revision 536b0662742c02347bc0e980a01041f333bce120](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120)。config・tokenizer・語彙のGit blob IDと既存重みのLFS SHAを上流メタデータにも照合し、すべて一致した。新しいモデル重みのダウンロードは不要だった。

CPU INT8・ネットワーク隔離・ローカルファイル限定で、既存Open JTalk WAVを入力し、以下を認識した。

```text
前に50センチ進んでください。
```

直接Whisper呼出しだけでなく、固定G04の `mcp_go2/speech_input.py` → `go2_voice_Yoshida.py` の保存音声経路でも終了0・同じ認識結果を得た。マイクや実機を使っていない。実行環境はfaster-whisper1.2.1／CTranslate2 **4.8.3**。基準機4.9.2との版差と、G06物理閉ループの未検証は残る。

## 2. 探索範囲と実績

| 探索先 | 実施した確認 | 結果・範囲 |
|---|---|---|
| GitHub本体 | 最新14ブランチ、PR2件のhead／merge参照を別bare領域へ取得 | 元の作業ブランチ・refsを変更せず検索 |
| Git履歴 | ローカルbackup・reflogも追加した合計101 commit、6,218 object | パスのあるblob4,962件を列挙、サイズ等の条件に合う4,933件をハッシュ・参照文で確認 |
| 関連fork | `ojiroy/PhysicalAI_GroupD` の全参照 | 2ブランチのcommitはいずれも検索済みの本体／PR参照に含まれる |
| GitHub配布面 | Releases、タグ、Actions artifacts、Issue／PR本文、Issueコメント・レビューコメント・commitコメント | Releases・タグ・artifactsは各0。Issue欄の2件は上記PR。各コメント一覧も0、追加の資産リンクなし |
| 所有者の別repo | R-Mayumiの公開リポジトリ一覧 | 公開repoは対象リポジトリ1件 |
| Linux側ファイル | 秘密設定・管理依存等を除いて123,647パスを列挙 | 自分の今回までのG06調査コピー等を除き122,458ファイルのSHAを計算。ファイル名が違っていても指定SHAを照合 |
| ローカルの圧縮書庫 | 55書庫パス、内包書庫も探索。重複を台帳で管理 | 80の書庫位置を記録、10,657 memberを確認、10,576件のSHAを照合。エラー0 |
| 他のローカルGit | PC内の21 repoについてref・reflogのパス名を検索 | 主要不足名・nonmotionの候補なし |
| 到達不能Git tree | 元repoの116到達不能treeをパス名で検索 | 主要不足名の候補なし。ファイル名を特定できない到達不能blobは内容を読まない |
| 文書内の参照 | ローカル／Git／書庫のMD・JSON・コード・台帳、対象PPTのXML・外部リンク | D班共有・許諾担当者からの受領指定を再確認。B02/B03／ノートブック／映像の具体的なダウンロードURLは未発見 |
| Windows側 | マウント済みWindows利用者のDownloads・OneDrive・Documents | ローカルで列挙できたのは10ファイルパス。対象資産名なし。クラウド上の共有物を検索したものではない |
| 外部媒体128GB | 12/21は直下の名前確認まで。12/22に再接続後の再帰探索・指紋照合を実施 | 593パスを列挙、588通常ファイルと7書庫をSHA照合。主要資産の新規実体なし。詳細は追加報告 |

GitHubの参照元は [R-Mayumi/PhysicalAI_GroupD](https://github.com/R-Mayumi/PhysicalAI_GroupD)、[関連fork](https://github.com/ojiroy/PhysicalAI_GroupD)。取得日時、API応答、検索コマンドと結果は証跡に保存した。GitHub／OneDriveプラグインは未接続だったため、Gitと公開APIを使用した。

## 3. 未発見の資産を具体化

| 必要資産 | 期待SHA・参照 | 現在の結論 |
|---|---|---|
| B02_INTERFACE.schema.json | `3fe426e2…74a4ea7` | 検索したファイル・書庫・Gitで同名または指定SHAの実体なし |
| B03 gateway.py | `49da2737…ca8c9b` | 同上。B03のnonmotion依存・正式な構成一式も未確認 |
| nl2fl_grid.ipynb | `182a28d7…803dc5f` | 同上。配布指示は許諾済み担当者からの受領 |
| nl2fl_classroom.ipynb | `8e32a229…d60d527` | 同上 |
| G06_DEMO.mp4 | `50c95d27…e8d5bcb3d` | 同上。配布元VIDEO.mdはD班共有担当への照会を指定し、公開URL未確定と記載 |

完全SHAは [不足資産一覧](MISSING_ITEMS_AND_OPEN_QUESTIONS.md) と証跡 `expected_assets.json` に記録した。B03補助4件が見つかったことを、gateway・観測契約・nonmotionを含むB03全体の受領と混同しない。

## 4. 検索の限界と安全な保全

- 通常の小ファイルSHA探索は2MiB以下。指定された既知のファイル名と動画候補は別扱い。Whisper tokenizerは2MiB超だが、Gitのパス探索で発見し、別途完全照合した。
- 内包書庫は384MiB以下・深さ5まで。今回は書庫探索エラーや上限による除外はなかった。大きな非対象バイナリをすべて読み込んだという意味ではない。
- `.env`／`local.env`、認証情報の格納場所・既知の鍵ファイル、ブラウザprofile、管理されたライブラリ領域等は探索内容の読取り対象から除いた。設定ファイルや探索対象コードを実行して資産を探していない。
- 新しいG06調査コピーを元資産と取り違えないよう、今回までに自分で作った調査領域はLinuxファイル探索から除外した。過去の原始配布物と移植領域は対象にした。
- OneDriveのオンライン共有、アクセス権のない資産、GitHubで公開・取得されていない履歴は未確認。外部媒体の再接続後の探索は追加報告で完了した。
- 現在の `master` とHEAD、既存モデル・Python環境は維持した。復元物と検索結果は今回の別領域へ保存し、過去2回の証拠manifestを保全した。

今回の資産探索でWhisper不足は解消したが、B02/B03主要資産が揃わないため大学PCのG06閉ループは引き続きBLOCKEDである。

[公開用の要約証跡](evidence/README.md)。原始証跡はローカルの `artifacts/df_rt_g06_investigation/20261221T174413+0900_asset_search/` に保存した。
