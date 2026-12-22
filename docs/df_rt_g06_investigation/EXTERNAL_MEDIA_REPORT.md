# 外部媒体の追加探索と実行準備の結果

実施日：2026-12-22 JST。対象媒体：`/media/scg-hp2/128GB`。

**外部媒体の探索は完了した。B02/B03主要資産・講義ノートブック2点・G06提出映像の新規実体は未発見。** 媒体内の7書庫は既存の探索済み書庫と全件SHA一致だった。大学SharePointへの参照が新たな手掛かりだが、匿名HTTP取得は403で、共有先の内容は未確認である。

並行して、手元で進められる専用環境・Native音声対応・G03/G04の参照配置・LLM比較を実施した。G06の物理閉ループは引き続きBLOCKED。実機やSimulator／Controllerを起動していない。

## 1. 外部媒体の探索

| 対象 | 方法 | 結果 |
|---|---|---|
| ファイル一覧 | 隠しファイルを含め、dotenv・認証情報・OS管理領域・AppleDouble等を除外 | 593パス、列挙エラー0 |
| 通常ファイル | 明示除外3件を除いた590件を検査。通常上限16MiB、対象名・動画は別扱い | 588件のSHA、テキスト550件、参照記録9件、読取りエラー0 |
| 大きな書庫 | 通常検査の上限を超えたものも別途ストリームで全バイトをSHA照合 | 下記7書庫すべて探索済み原本と一致 |
| 過去の作業領域 | `university_pc_reproduction`、`.old`、`.old_2`、2つのworkspace等 | 不足資産の新規候補なし |
| Git履歴 | 媒体内で見つかったSDK repoのref・reflog、834objectのパス名を確認 | gateway、B02 Schema、nonmotion、2ノートブック、映像の候補なし |
| 拡張子のないファイル | ファイルの種類を署名から確認 | 新たな配布書庫なし |
| 追加監査文書2件・PPT | GitまたはDownloadsの原本と指紋照合 | いずれも探索済み資料と一致 |

7書庫は標準Rev1.1 ZIP、Recreate_SIM ZIP、sim-to-real ZIP、R2引継ぎtar、CycloneDDS backup ZIP、Python package backup tar、script backup tar。全体SHAが一致したため、以前の内包書庫・member照合結果を再利用した。今回別内容を見落とさないよう、名前だけで同一と判断していない。

鍵ファイル2件は内容探索から除外し、`link.txt` は共有URLを記録しない専用処理で確認した。実設定の `.env`／`local.env` と `OpenRouter_API_key` は読み取っていない。媒体へのファイル書込みは行っていない。

## 2. SharePoint参照

媒体の `link.txt` に大学SharePointドメインへの参照があった。URLとクエリの値はログ・調査書へ転載していない。

認証情報を与えないHTTP GETは403だった。認証不足・共有権限・テナント等の制約のどれによる拒否かは未判定で、フォルダの内容も未確認。現在確認できる接続にはSharePointがなく、オンライン探索には大学アカウントでのSharePoint接続と当該共有先への読取り権限が必要である。接続を案内済みだが、接続完了とは扱っていない。

最初の実行申請は自動承認レビューの時間切れで未実行。その後1回の再試行が実行され、上記403を記録した。認証情報の取得、ログイン代行、権限変更、第三者への連絡はしていない。

## 3. 専用環境を構築して確認したこと

| 対象 | 採用構成・結果 | 検証の境界 |
|---|---|---|
| 形式計画 | Python3.10の新規venv。配布lockの8指定版をすべて導入し、依存検査PASS | 元のConda prefixは維持 |
| 意味検査 | flloat・生成DFA・G06評価器・直接定義した期待条件を340トレースで照合、全件一致 | 固定仕様の部品検証 |
| PiTCT native計算 | 4状態plant、1状態spec、積4状態、trim後3状態の実計算が成立 | 講義ノートブックのGrid／教室とは別の小規模fixture |
| ASR | Python3.12の新規venv、faster-whisper1.2.1、CTranslate2 **4.9.2**、PyAV **17.1.0** | 指定された主要2版を揃え、PyAVは既存成功環境に基づく互換版 |
| G04音声認識 | private net/PID名前空間・local-files-onlyで元G04の保存音声入口を実行、終了0。「前に50センチ進んでください。」を認識 | マイク・外部推論API・実機を使わない |
| G03/G04参照配置 | 指定commitからG03の30ファイル、G04の86ファイルを作業領域へ配置。MCP PythonでOwner／presentationのimport成功 | dotenv・モデル・生データ等は除外。Owner Callや統合GUIの全体実行は未検証 |

ASRの初回構築ではsystem Pythonにensurepipがなく、既存pipの `--python` で新規venvだけを対象に導入した。管理者権限やOSパッケージ変更は使っていない。

さらに、固定する主要2パッケージだけを指定するとPyAV19.1.0が選ばれ、`av.open(..., metadata_errors=...)` のTypeErrorで音声デコードが失敗した。既存の認識成功環境にあるPyAV17.1.0へ専用venvだけを固定して解消した。初回の失敗も保全した。`pip check` だけではこのAPI不整合を検出できなかった。

最終版の全依存をfreezeし、取得wheelのSHA付きlockも作成した。形式計画は10パッケージ、ASRは23パッケージ。GraphvizのPythonパッケージは導入したが、nativeの `dot` は未配置で、図のレンダリングは未検証。

## 4. Native音声対応

固定G06から分けた作業コピーの次の3ファイルに変更を加えた。

- `sim/execution/play_demo_wav.py`：Pulse接続先・sinkを設定可能にし、Nativeの既定値も使えるようにした。
- `sim/execution/supervisor.sh`：WSLgの接続先を常に強制せず、明示設定・既存セッション・ローカルソケットを扱う。
- `local.env.example`：秘密を含まないNative設定例を追記。

`DFRT_PULSE_SERVER` と `DFRT_PULSE_SINK` の明示設定を優先し、空文字はPulseの既定値を選ぶ。未指定でWSLgソケットがある場合は従来の接続先を維持する。

既存の2.915秒のOpen JTalk WAVについて、Native既定接続先への書込み・drain・解放が約3.062秒で終了0。実際の聴取は確認していない。最初は試験環境からXDG_RUNTIME_DIRを除外していたため接続失敗6となり、通常のセッション変数を引き継いで解消した。音量・既定sink・音声デーモンの設定は変更していない。

差分は証跡の `native_audio.patch`、変更前後SHAは `native_audio_changed_files.json`。元版MANIFESTは保全し、派生コピー用に `WORKING_COPY_MANIFEST.sha256` を別に作成した。Supervisorの音声部分の指紋は変わる。技能、監視モジュール、上位鮮度、距離条件、停止判定は変更していない。Owner Callを含む全体とWSLg上の回帰は未検証。

## 5. このPCでLLM比較を新規実行

指定SHAのQwen3.5-4B Q4_K_Mと元の比較プログラムを使用した。CPU4スレッド、GPU layers0、context4096、parallel1、reasoning off。外部へ経路のない専用ネットワーク・PID名前空間内で、14入力を直接LTLf／構造化Intentの両方へ各1回与えた。再試行・修正・成功出力の選別は0。

| 方式 | 応答数 | 構文適合 | 意味適合 |
|---|---:|---:|---:|
| 直接LTLf | 14 | 14/14 | 6/14 |
| 構造化Intent | 14 | 11/14 | 6/14 |

これは保存ログの再集計ではなく、今回の新しい28応答。基準機の構造化5/14も元の記録として保持した。判定が異なったのは構造化の `holdout_two_vetoes` 1件。実行条件等による差の原因は特定していない。今回の件数だけで方式の優劣や汎用精度を確定しない。

元の比較スクリプトへ `PYTHONPATH` で作業コピーrootと `sim` を渡し、出力先の親 `evidence/` を準備した。元スクリプトのプロンプト・期待式・判定関数を変更していない。元の基準ログは `comparison/results.jsonl`、今回の生応答は派生コピーの `evidence/comparison/` に保存した。

専用LLM serverは終了・wait済み。新たな運動要求、ROS、MuJoCoの起動は0。

## 6. 現在の残作業

1. 大学SharePointの認証済み接続で資料の所在を確認する。
2. 指定版B02 Schema・B03 gatewayとnonmotion等の依存一式、許諾済みノートブック2点、提出映像を確認・照合する。
3. 受領後、講義版の計算と、隔離MuJoCoの文字／TTS・禁止・重複・`:new`・GUI・通知・回収を通して実測する。
4. 元資料の異常時停止未確認・低位オドメトリ途絶FAILは維持し、独立した測定で評価する。

PPTの全スライドの実レンダリング、製品ソース全体の異常系レビュー、Owner Call・Native GUI全体の回帰も未完了である。今回の部品検証だけでG06の独立再現PASSにはしない。

[公開用の要約証跡・環境lock・可搬差分](evidence/README.md) をGitに収録した。原始証跡・復元物・構築環境はローカルの `artifacts/df_rt_g06_investigation/20261222T105553+0900_external_media/` に保存した。
