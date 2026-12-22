# 第四部 G06 Rev0.4：大学PC追加調査書

調査日：2026-12-21（JST）／対象：scg-HP2、Ubuntu 24.04.5 Native。

12月22日追記：[外部媒体探索・環境整備・新規比較](EXTERNAL_MEDIA_REPORT.md) を実施。指定ASR2版の専用環境とPyAV互換固定、形式計画環境、Native音声部品対応、G03/G04参照配置を整備した。新規28応答は直接・構造化とも意味6/14。大学SharePoint参照は匿名取得403で内容未確認、B02/B03主要資産は引き続き未発見。

最新追記：[徹底探索](ASSET_SEARCH_REPORT.md) で元のinvestigateブランチからWhisper補助ファイルを復元し、既存重みの上流SHA一致とG04保存音声の認識成功を確認した。以下の初回Whisper失敗記録は履歴として保全する。

再点検追記：同日の [網羅性点検](COMPLETENESS_AUDIT.md) で、公開例の実Firefox操作、Native音声接続、G04正式音声入口、圧縮ファイル・Git履歴の追加調査を行った。B03補助4件が既存ZIP内で指定SHA一致と分かった。以下の初回試験記録に対する更新点と、引き続き未完了の作業は同文書に記載する。

## 1. 判定

**調査実施範囲はPARTIAL。大学PCでのG06閉ループ再現はBLOCKED。** 公開マップの計画、時刻判定、固定契約の読込み、MCPの未準備時拒否、固定LLMから抽象技能計画、Open JTalkのWAV生成と復元後のG04音声認識はこのPCで確認した。講義用ノートブックとB02/B03主要資産が未発見。WSLg固有の音声処理にはNative向け対応が必要で、ASR実行環境の版差も残る。

今回の調査に実機は不要。MuJoCoの限定仮想閉ループを再現する工程であり、本体の回避・異常時停止・実機安全は別検収である。

不足品の具体名、想定入手先と再開条件は [不足資産・不明点](MISSING_ITEMS_AND_OPEN_QUESTIONS.md) にまとめた。

## 2. 採用した資料と保存先

ユーザー指定の `eature/df-rt-g06-rev04` はリモートに存在せず、`feature/df-rt-g06-rev04` を確認した。調査開始時の作業ブランチは以前の `investigate/sim-to-real` ではなく `master`、HEADは `0b8f1f090250112c9426d79797708abbc0fd8cea`。既存作業を保つためcheckoutを変更せず、固定コミットから別領域へ出力した。

| 資料 | 固定内容 |
|---|---|
| G06ブランチ | `feature/df-rt-g06-rev04`、`93337e65da3ba821b9e4aaa48cdfdd139b0d281e`。リモート照合記録あり |
| ダウンロード版PPT | `/home/scg-hp2/Downloads/第四部_全体システムロジック設計 Rev0.4.pptx`、855,439 bytes、13枚 |
| PPTのSHA-256 | `a29f11bb366ed4a14f9c48b4d9362c58c7568649a7f4972a82fd7f2d4244ff0f` |
| 主な実行指示 | ブランチの `README.md`、`docs/DEPENDENCIES.md`、設計MDの§8.6、PPTスライド13 |
| 判定の参照 | `G06_REPORT.md`、`ACCEPTANCE_MATRIX.md`、`INTEGRATION_VERIFICATION.md`、`DIAGNOSIS.md` |

公開用の [要約証跡と差分](evidence/README.md) をGitに収録した。原始証跡のローカル保存先は `artifacts/df_rt_g06_investigation/20261221T171152+0900/`。`references/` に原本、`work/` に試験用コピー、`evidence/` に入力台帳・コマンド・標準出力・失敗記録を保存した。G06の66ファイルを保存し、配布MANIFEST対象65件は全件一致した。これは固定コミット内の整合確認であり、別経路の配布承認を代替しない。

G03は `5594d611cc24fc56dcebb58f909f9df4bbe90e7a`、G04は `1247763d575ab5eed52ac0bf8487baabd7622def` をローカルGitオブジェクトで確認した。参照用に必要な一部ソースを出力したが、これらを依存一式の完全な配置とは扱わない。

## 3. 元指示との対応

設計MD §8.6の順番で判定を分けた。

| 順序・要求 | このPCで実施したこと | 現在の判定 |
|---|---|---|
| 1：固定commit・SHA・依存・環境 | G06配布台帳、固定モデル、第三部の技能／共通Schemaを照合。環境・Git・ローカル資産を調査 | PARTIAL：主要原本は確認、外部依存に不足 |
| 2：Grid 4/6手、教室30手・16+14手、全遮断 | 独自公開マップで通常14手・迂回16手・NO_ROUTEを確認。講義由来の地図とは異なる | 講義版はBLOCKED。公開例はPASS（抽象計画のみ） |
| 3：文字／TTS→0.40〜0.60 m、停止・立位、同一ID | 固定LLMの1回の文字推論、抽象技能計画、TTS WAV生成まで | MuJoCo閉ループはBLOCKED。移動距離・停止の新規測定なし |
| 4：移動禁止・完了後の重複・`:new` | 未準備時MCP拒否、論理式の不動制約を検査 | 物理セッションでの3項目はBLOCKED |
| 5：GUI・音声・終了・証拠 | 公開デモHTTP、実Firefoxで通常・迂回・遮断の操作、試験所有サーバーの回収、ログを保存 | PARTIAL：統合GUI、通知再生、物理終了回収は未検証 |

## 4. このPCで得た実測・実行結果

表中のファイル名は証跡基点の `evidence/` 以下。PASSは記載した範囲だけを意味する。

| 確認対象 | 結果 | 証跡 |
|---|---|---|
| 配布ソース | `sha256sum --strict -c MANIFEST.sha256`、65件一致、終了0 | `source_release_manifest.stdout.txt` |
| 公開マップ | 通常14手、障害追加で16手、全出口遮断でNO_ROUTE。隣接遷移、禁止セル回避、到達順、現在位置の保持を検査 | `public_classroom_offline.stdout.txt`、`independent_offline.stdout.txt` |
| 有限トレース論理 | 4種類の仕様・長さ1〜4の計5,080トレースについて、直接定義した期待条件と評価器／DFAの受理を照合、全件一致 | `offline_probe.py`、`independent_offline.stdout.txt` |
| 保存済み比較結果 | 28記録の集計は直接14/14構文・6/14意味、構造化11/14・5/14。`actual` のある25件を再照合し保存判定と一致 | 同上。新規28回推論ではない |
| 時計の回帰 | 壁時計後退、5秒ちょうど、5秒超過、単調時計未来、別セッション、不正観測を検査。system Pythonと固定MCP環境で終了0 | `clock_regression.stdout.txt`、`clock_pinned_mcp.stdout.txt` |
| 第三部の固定契約 | 共通Schemaと固定技能の指定SHAが一致。G06の `Contract()` で公式意味検査を読込み、ActionRequest／ActionResult validatorを生成、終了0 | `standard_native_assets.json`、`fixed_contract_load.stdout.txt` |
| MCP stdio | 3ツールを列挙。未準備の前進は `SIMULATION_NOT_READY`、提案ファイルなし。stopは要求ファイルを作り、`physical_stop_confirmed: null` を維持 | `mcp_no_runtime_unsandboxed.stdout.txt`、`work/G06/sim/runs/g05-no-runtime-9d98fe10/` |
| 公開デモHTTP | `/` と `/state` は200、存在しないURLは404。配信HTMLは原本と一致。専用net/PID名前空間でloのみ・経路なしを確認 | `public_classroom_http_v2.stdout.txt`、`http_state.json` |
| 実LLM→抽象計画 | 指定SHAのQwen3.5-4B Q4_K_M、入力「前に50センチ進んで。」を1回推論。`F at_goal & G !collide`、意味一致、抽象技能 `FORWARD_050` を得た。再試行0、運動発行なし | `fixed_model_hash.json`、`local_llm_response.json`、`local_llm_component.stdout.txt` |
| Open JTalk | G03固定ソースと既存辞書・音声で「前に50センチ進んでください。」を2.92秒のWAVに生成、終了0 | `open_jtalk_component.stdout.txt`、`g06_tts_input.wav` |
| Whisper-small読込み | ローカルモデルは `model.bin` のみ。CPU INT8／local_files_onlyで `Cannot load the vocabulary from the model directory`、終了1 | `whisper_component.stderr.txt`、`whisper_cache_inventory.json` |

実LLMは既存のnative `llama-server` を専用ネットワーク名前空間内で起動し、alias、port 19679、context 4096、parallel 1、jinja、reasoning offを指定した。CPU用にGPU layers 0、threads 4を追加した。これは基準機のWindows推論と同一の計算基盤ではないが、モデルSHAと要求内容を記録している。LLMからAdmission・ROS・MuJoCoへの接続は今回行っていない。

標準サンドボックス内の初回MCP試験は45秒でタイムアウト、HTTP試験はnetlink操作拒否だった。限定したサンドボックス外実行で、外部通信できない専用名前空間を作り直して疎通を確認した。初回の失敗記録も保持した。HTTPの最初のsysfs列挙は外側の表示が混入するため、最終判定は `ip -j address/route` を使うv2による。

HTTPとLLMの子プロセスは終了・wait済み。MCPは専用PID名前空間の終了で子を含めて回収した。これはG06物理ワークロードの正常回収を検証したものではない。

## 5. PowerPoint・設計・コードの注意点

### 5.1 同名Rev0.4のPPTは異なる

ブランチ同梱 `docs/Part04_Rev0.4.pptx` は291,519 bytes、SHA-256は `fbbb4756b7d4b14ef70a2b79a6cf0c8543e3ea94ce8100ea4e366d3e93555f88`。ダウンロード版とはスライド9・12のテキストが異なる。

- スライド9：ダウンロード版は「実ブラウザで収録した教室の抽象計画」と説明し、一部補足図の文言を省略している。
- スライド12：ダウンロード版は役割名を個人名へ具体化している。末尾の「役割・日程はD班で協議のうえ決定する」を維持し、確定分担とは扱わない。

スライド本文13枚、ノート9件、埋込み画像8件を抽出し、教室・仮想動作の埋込み画像2件も目視した。本文の差分は `presentation_text.diff`。スライド全体のPowerPointレンダリングや配置崩れの検査はしていない。基準機の「全13枚レンダリング済み」をこのPCの検証結果へ転記しない。

ノートにはRev0.3原稿と上位鮮度0.6秒の記述が残る。本文・Rev0.4のG06追補と試験プロファイルを区別する。表紙の2026-12-23は発表予定日であり、今回の実施日は12-21である。

### 5.2 鮮度と距離は実験プロファイル別

| 項目 | 旧L01〜L07 | G05/G06専用仮想プロファイル |
|---|---|---|
| 上位観測鮮度 | 0.6秒 | 5.0秒、同一セッション単調時計 |
| 前進距離の基準 | 旧検収0.50〜0.53 m | 世界X変位0.40〜0.60 m、目標0.50 m |
| 低位の監視 | 既存設定 | 既存設定を継承。上位5秒への変更とは別 |

旧試験の不合格を新しい距離幅で遡及合格にしない。停止・立位・同一request_id・終端観測等も必要で、距離だけでは成功にしない。

### 5.3 公開マップの「発行0」の証拠の限界

`classroom.py` は独自6×5マップで、PPTにある講義教室8×6の30手とは異なる。今回の14手／16手は公開例の正しい結果であり、講義教室の再現成功ではない。

公開例の `sealed_dispatches_after_update=0` は返却辞書に直接書かれた定数である。NO_ROUTEは実際に探索して確認しているが、0という表示から実行チャネルのdispatch計測を証明できない。運動不発行の検収には、完全閉ループで提案・要求・技能起動ログを照合する必要がある。

### 5.4 Nativeでの音声再生は未対応箇所がある

`sim/execution/play_demo_wav.py` は接続先 `unix:/mnt/wslg/PulseServer` とsink `RDPSink` を直接指定する。SupervisorにもWSLg PulseServerの設定がある。このPCには当該ソケットがないため、環境変数を設定するだけでは前者を切り替えられない。

一方、このPCには `libpulse-simple.so.0` とnative Pulseソケットが存在する。音声基盤全体を「未導入」とは判定しない。Nativeの接続先・sinkを設定可能にする移植と、生成→再生→drain→終了の検証が必要。今回、スピーカー再生と録音・マイク入力は実施していない。

## 6. 過去調査から更新すべき認識

第三部が依存不足のままという12月10日時点の判定を、今回の状態へそのまま引き継がない。12月12日のnative移植領域と12月15日の第四〜六部配布物・移植領域が存在する。

今回参照した第三部は、証跡ルートの `standard_native_assets.json` に絶対パスを記録した `20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD`。共通Schema、固定技能、ROS環境スクリプト、2つのPython入口の存在を現在確認した。過去の記録にはSimulator／Controller・固定前進・停止の検証があるが、今回それらの物理試験を再実行したわけではない。

`Recreate_SIM_20261213.zip` と大学PC内のnative移植資産は旧L13〜L23の有力な既存入力である。ただし、G06が指定するB02/B03と同一という証拠はなく、旧A02/A03等で名前だけを合わせて代用しない。G03/G04のソースとMCP固定版も既に存在する。新たにOneDriveから全資産を取得し直す必要がある、とは結論しない。

## 7. 基準機結果との分離

ブランチはG06総合PARTIALを報告している。文字ΔX 0.525590 m、TTSΔX 0.515613 mの成功は基準機の既存測定であり、今回の大学PC測定ではない。別文字試行では低位オドメトリ途絶FAIL、物理停止未確認の記録を残している。

さらにRev0.4の公開入口をN02の別作業コピーで動かした記録も、`ODOMETER FEEDBACK TIMEOUT` のFAILである。公開版TTSの通し成功と大学PCの独立再現は、配布側自身も未検証としている。今回の部分テストでこれらをPASSへ変更しない。

## 8. 作業境界と成果物

新規の調査書・不足品一覧・再実行可能なオフラインプローブ・コマンドログ・原本台帳を作成した。G06製品ソース、既存の第三部環境、作業ブランチは変更していない。実機への通信・探索・指令、外部推論API、マイク入力、GitHub pushは実施していない。

実設定の `.env`／`local.env` は読んでいない。新ブランチの秘密を含まない `local.env.example` のみ、必要な参照変数を確認した。依存不足は代用品で埋めず、[再開条件](MISSING_ITEMS_AND_OPEN_QUESTIONS.md) を明記して残した。
