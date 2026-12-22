# G06 Rev0.4：不足資産・不明点と再開条件

2026-12-21（JST）。[調査書](INVESTIGATION_REPORT.md) に対応する。実機は今回の独立仮想再現には不要。

同日再点検で、B03補助4件を既存ZIP内に発見し指定SHAと照合した。公開GUIの実Firefox操作とNative音声の接続も追加確認した。[網羅性点検](COMPLETENESS_AUDIT.md) に未実施作業も含めて記載した。

最新：[徹底探索](ASSET_SEARCH_REPORT.md) でWhisper補助ファイルを元のinvestigateブランチから復元し、G04保存音声の認識に成功。Whisperモデル一式は受領待ちから外す。B02/B03主要資産・ノートブック・映像は引き続き未発見。

12月22日：[外部媒体探索と実行準備](EXTERNAL_MEDIA_REPORT.md) まで実施済み。大学SharePointへの参照を発見したが匿名取得403。指定版ASR・形式計画の専用環境、Native音声部品対応、G03/G04の参照配置、新規28応答の比較を追加した。

12月22日追記：[新規開発記録ZIP](DEVELOPMENT_RECORDS_REPORT.md) でもB02/B03・ノートブック・映像原本は未発見。`DTEAM_G06/Rev0.3/` が保存先の手掛かりとなり、第七部MD、第二部正本の版対応、実機B05/B06記録への照会を [追加提供資料一覧](REQUIRED_MATERIALS.md#6-新しい開発記録から分かった探し方参考資料) に追記した。画像転記による教室地図の補助計算は、原ノートブック検収と区別する。

## 1. まだ揃っていない資産

「実行資産」は文書以外に実際の起動・観測・検査で読み込むコード、Schema、モデル、補助スクリプト等を指す。新G06ブランチに全部が同梱されているわけではない。

B02/B03と講義ノートブックは指定の配布元への確認が必要。Whisperモデルの補完は既存Git資産で解消した。

| 優先 | 必要なもの・内容 | 指示にある入手元 | OneDriveとの関係・現在の状態 |
|---|---|---|---|
| P0 | **B02_INTERFACE.schema.json**：G06 Observerが用いる観測契約。第三部の共通Action Schemaとは別 | `docs/DEPENDENCIES.md` のD班固定版 | D班共有から受領する指定。OneDriveの具体的な共有先は資料にない。確認範囲では未発見 |
| P0 | **B03主要資産・構成一式**：`gateway.py`、`L05/implementation/`、`nonmotion/src/`・`nonmotion/tests/` と参照依存 | 同上 | gateway等は未発見。implementationの補助4件は既存ZIP内で指定SHA一致と判明し追加受領不要。一式の版・ディレクトリ対応は引き続き未確認 |
| P0（講義版） | **nl2fl_grid.ipynb** と **nl2fl_classroom.ipynb**：元の地図・PiTCT計算を再現する許諾済みノートブック | 許諾済み担当者から受領する指定 | OneDriveにあるとの記載はない。講義担当者等の許諾・配布経路を確認。公開6×5地図で代用しない |
| P2（映像照合） | **G06_DEMO.mp4**：393.836秒の提出映像 | `docs/VIDEO.md` のD班共有担当へ照会 | D班共有の指定だが公開URL・OneDrive内パスは未確定。なくても部品試験は可能。全録画・音声4件の再照合には必要 |

B02/B03は固定版の**ディレクトリ構造を保った一式**と配布元・版を受領する。既に分かっている期待SHAは以下。新しいハッシュの再承認を求めているわけではなく、受領物をこの台帳と照合する。

```text
49da273795d2a1c8fa2c9cbef76e848905b789516dc7dc47eae134babfca8c9b  gateway.py
3fe426e2ebc66fbc84bc7e2403758bf40c489b2952862da124fbbe9fa74a4ea7  B02_INTERFACE.schema.json
2ded8d436cb5daaca7ac53777102e8ea9849916cbefd8c561945d8582dc7ce3e  controller_check.sh
ce1b9c46271e6a545255d51ef5a1861c6f2fa778cb8ff896a8c12bd5a1238125  lifecycle.sh
aabf21d369e1681ccb8d91780dc90374ab891e7bcb1a2f8337538109e3a9a2e6  list_controllers.py
52eaba05e807f6e958bcbfb66705e3f5e5ba28d8469936f03626c10b08de1821  record.py
182a28d741ca645f87f200f8f7f85326c9a69656d71657999ce9007d9803dc5f  nl2fl_grid.ipynb
8e32a2294daede6d08e7232c7ebf296c828065cdbfb4a151b0e81875eb60d527  nl2fl_classroom.ipynb
50c95d275984fbe3c729d586d9fe4750e25932c452e1b6e189bee46e8d5bcb3d  G06_DEMO.mp4
```

最初の6件は配布元の `docs/DEPENDENCY_ASSETS.sha256`、ノートブック2件は `docs/DEPENDENCIES.md`、映像は `docs/VIDEO.md` による。単独の自己申告ハッシュに置き換えず、版と対応付ける。

## 2. 追加でOneDriveから取得する必要がないと分かったもの

| 資産 | 現在の所在・確認結果 | 残る作業 |
|---|---|---|
| G06のソース・設計・公開例 | `origin/feature/df-rt-g06-rev04` の固定commit。66ファイル保存、MANIFEST対象65件一致 | 現在の原本を使用する |
| G03 Owner Call／TTSソース | `feature/go2-owner-call`、commit `5594d611cc24fc56dcebb58f909f9df4bbe90e7a`。12/22領域へアプリ30ファイルを配置、MCP Pythonでimport成功 | 完全な仮想Owner Call・終了処理は未検証。モデル・生データ等を除いた参照配置 |
| G04 GUI／Whisper接続ソース | `feature/go2-presentation-gui`、commit `1247763d575ab5eed52ac0bf8487baabd7622def`。アプリ86ファイルを配置、presentation import成功 | MuJoCoと接続した統合GUIは未検証 |
| 第三部native移植環境 | `artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD` | 固定技能と共通Schemaは指定SHA一致。G06と組み合わせた物理再検収は未実施 |
| Qwen3.5-4B Q4_K_Mとllama-server | `20261215T100742+0900_recreate_sim_l13_l23/` 以下。モデルSHA `25082a7d…1418c` 一致、1回の推論で形式計画成功 | Native起動手順を本番実行入口と接続。モデル本体の追加受領は不要 |
| MCP用環境 | リポジトリの `.venv-mcp/`：Python3.12、MCP2.3.0、jsonschema4.26.0 | MCPの未準備時拒否と停止要求は疎通済み。ROS側Pythonとは分ける |
| Open JTalk実行ファイル・辞書・声 | `make_code/perception/data/open_jtalk/`。固定G03ソースでWAV生成成功 | Nativeの音声再生と終了処理を別途検証 |
| 旧L13〜L23配布物 | Downloadsの `Recreate_SIM_20261213.zip`、12月15日の移植・監査領域、`R2_HANDOVER_20261216/` | 既存資産として再利用を調査。B02/B03と同一と仮定しない |
| B03が参照する補助4件 | 上記ZIP内のACTION release、`evidence/A03_R06/implementation/`。controller_check・lifecycle・list_controllers・recordの指定SHAが全件一致 | 主要gateway・nonmotion等と組み合わせる版と配置を確認する |
| Whisper-small CT2 | 元investigateブランチの補助4ファイル＋既存重み。上流revisionと全件整合し、今回領域の `recovered/Whisper-small-CT2` へ復元 | G04保存音声で認識成功。CTranslate2の版差と完全閉ループは別検証 |

モデルとnative実行ファイルの絶対パス・完全SHAは証跡の `dependency_candidates.json`／`fixed_model_hash.json` にある。既存の標準ZIPについて以前完了した受領・SHA照合をやり直す必要はない。

## 3. ファイル受領以外で必要な対応

| 項目 | 現状・不明点 | 完了条件 |
|---|---|---|
| ASR実行環境 | 12/22専用venvでfaster-whisper1.2.1／CTranslate2 **4.9.2**を導入しG04保存音声認識に成功。PyAV19.1.0のAPI不整合を17.1.0固定で解消 | 固定版の環境準備は完了。TTS→MuJoCo全体はB02/B03受領後に検証。既存ros_aiは維持 |
| PiTCT等 | 専用Python3.10環境へlockの8版を導入、意味340トレースとnative DES積・trim計算に成功 | 許諾済みノートブックでの計算は未実施。Graphvizのnative dotと図の表示も未検証 |
| Nativeの音声出力 | 作業コピーで接続先／sinkを設定可能にし、2.915秒WAVの書込み・drain・解放が終了0 | 部品実装・検証は完了。WSLg回帰とOwner Callを含む仮想全体は未検証 |
| Native／Conda互換性 | 第三部native環境はあるが、G06はWSL2／WSLgを基準としている | B03 helpers、ROS Python、SDK、Controller、Viewer、観測、Owner Callを同一の隔離セッションで再検証 |
| GUI検査 | 公開例は実Firefoxで3種のボタン操作・終端DOM表示を確認。統合ダッシュボードは未検証 | MuJoCoの実測結果と統合GUI表示を照合し、必要な録画・画面を保存 |
| PPT正本 | Downloads版とブランチ版でスライド9・12が異なる。ノートはRev0.3のままの箇所あり | 発表に使う正本を確定し、必要ならノートのG06追補を統一。担当名・日程案は共同確定事項と区別 |
| 公開例の発行数 | `sealed_dispatches_after_update=0` は定数 | 提案・MCP・ROS・技能起動の実記録から遮断後／禁止／重複／新タスク入力前の0件を検収する |

これらは調査結果であり、依存不足を理由に既存の低位監視を緩めたり、観測時刻・停止判定を書き換えたりしない。

## 4. 探索範囲と「未発見」の意味

全ローカルbranch／origin追跡refの先端ツリーを、対象ファイル名で調べた。B02 Schema、gateway、2ノートブックは見つからなかった。G03/G04のソースはGitにあった。

ディスクでは既存の大学PC調査・移植領域、`ros_ai_workspace`、既定の `df-rt-deps`／`df-rt-models`、Downloads・Documents・Desktop・runs、既存音声資産、Hugging Face／Whisperキャッシュ等を確認した。細目は `dependency_candidates.json`、`additional_dependency_search.json`、`git_dependency_search.json`、`whisper_cache_inventory.json`。ZIPの外側の配布台帳も参照した。

OneDriveそのもの、別PC、全Git履歴、すべての圧縮ファイル内部を網羅したという意味ではない。実設定の `.env`／`local.env` は探索内容の読取りから除外した。新しい共有先が分かれば、まず対象ファイル名と期待SHAで追加照合する。

再点検では、Downloads ZIPと内包ZIP・R2引継ぎtarの計8コンテナ、および主要不足ファイル名について全ローカル到達可能refの履歴検索まで広げた。B03補助4件を発見したが、gateway・B02・2ノートブック・映像は未発見。未取得履歴や別名ファイル、OneDriveまで網羅するものではない。

さらに最新の徹底探索では、GitHub14ブランチ・PR参照とローカルreflogを含む101commit、約12万ファイルのSHA、55書庫パスと内包を含む80書庫位置まで確認した。Whisper補助ファイルをGitから復元済み。Windows側のDownloads・OneDriveローカル内容も確認したが対象資産なし。外部媒体は利用者が取り外したため再帰探索未完了、OneDriveオンライン共有は未接続。詳細は [徹底探索結果](ASSET_SEARCH_REPORT.md) を参照。

12月22日、外部媒体の再帰探索と書庫SHA照合を完了。新規主要資産なし。媒体内の大学SharePoint参照は匿名取得403で、認証済みの接続と共有先の権限確認が必要。URLは転載していない。

## 5. 再開する順序

1. B02/B03一式のパスと版を確定し、上記6件と依存ディレクトリを確認する。ノートブック2件も許諾付きで受領する。
2. 講義版を独立環境で再現し、Grid4/6手、教室30手・16+14手、全遮断を検証する。公開例の14/16手と混ぜない。
3. 構築済みの指定版ASR環境と復元モデルを使用する。G04保存音声経路は4.9.2でも確認済み。実設定 `.env` を読まない起動方法を維持する。
4. Native音声の作業コピーと配置済みG03/G04を用い、G06／第三部の全体互換性を検証する。参照パスは今回領域のruntime_paths.jsonに記録し、既存環境は維持する。
5. 隔離されたMuJoCoで文字1回、独立セッションのTTS1回、禁止、達成後重複、`:new` の入力前無発行、GUI、通知、回収を確認する。同一ID・世界X変位・停止・立位を記録する。
6. オドメトリ途絶ならFAILと停止未確認を保持し、成功試行だけへ差し替えない。最後に原始証拠とハッシュ台帳を更新する。

当面ユーザー側で探す優先物は **B02/B03一式** と **許諾済みノートブック2件**。映像は発表録画の独立照合を行うときに追加する。モデル・MCP・Open JTalkは既存資産を再利用できる。
