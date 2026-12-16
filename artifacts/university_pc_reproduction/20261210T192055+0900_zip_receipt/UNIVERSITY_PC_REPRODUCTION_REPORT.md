# 大学PC環境再現報告

実施日: 2026-12-10 JST（Asia/Tokyo）  
作業ブランチ: `investigate/sim-to-real`  
開始時HEAD: `0b8f1f0`（完全なIDは証拠内 `git_head_before.txt`）  
根拠: [大学PC施工指示 Rev0.1](<docs/Project 04：Unitree Go2_大学PC環境再現_Codex施工指示.md>)

**総合判定: BLOCKED。事前調査、隔離下の依存診断、固定参照の配置は実施済み。第三〜六部の標準環境構築・正式検収は未完了。** 19:20 JSTの追補で第三部ZIPを受領し、実測SHA-256を算出した。配布元から別途受け取る期待SHA-256が未提供のため、正式照合・展開・構築は保留。既存環境の代用や未承認の移植は行っていない。

## 1. 施工先と証拠

- 既存checkout: `/home/scg-hp2/pyhai_go2_workspace`。ブランチ切替、既存checkoutへのfetch、merge、commit、pushは実施していない。
- 新規作業先 `R`: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T183850+0900`
- 証拠 `E`: `R/evidence`。コマンド、開始・終了時刻、終了コードは `E/commands.jsonl`、ROS再診断は `E/ros_diagnostic_retry1/commands.jsonl`。
- 固定参照: `R/references/upstream.git` と `R/references/{part03,part04,part05,part06,machida,yoshida,uwb,lidar}`。既存checkoutとは独立したbare repositoryから書込み不可の参照ファイルを出力した。`.env*` とシンボリックリンクは出力・閲覧対象から除外。
- `R/workspaces` は予約用の空ディレクトリ。標準環境を配置済みと扱わない。`$HOME/DTEAM_GO2_STANDARD`、`COGNITIVE`、`PERCEPTION`、`ACTION` の4作業先は現存せず、新設もしていない。
- 証拠manifest: `R/EVIDENCE_MANIFEST.sha256`。取得ファイルの観測SHA・Git blob ID: `E/reference_manifest.json`。これらは班の承認済み配布ハッシュの代用ではない。
- 生ログ・画像・参照コードはローカル保存。`.gitignore` に `/artifacts/university_pc_reproduction/` を追加した。OneDrive作業先は未特定のためコピーしていない。
- 起動入口と今回の実施範囲: [簡潔なREADME](docs/university_pc_reproduction/README.md)。初回終了時点の本報告とREADMEの写しは `R` に保存。ZIP受領追補の証拠・写しは末尾11節の独立ディレクトリに保存。

## 2. U01: 対象PCの実測

| 項目 | 対象PCの実測 | 標準との差異・証拠（E配下） |
|---|---|---|
| OS / architecture | Ubuntu 24.04.5 LTS、Linux 7.0.0-38-generic、x86_64、native Linux | 基準Ubuntu 22.04と不一致。WSL/WSLg/Windowsは非該当。`os.stdout.txt`、`kernel.stdout.txt` |
| CPU | AMD Ryzen AI 5 340、6 core / 12 thread | `cpu.stdout.txt` |
| RAM | OS認識14,403,366,912 B、約13.41 GiB。開始時available約7.16 GiB | 推奨16 GBに対し認識容量は少ない。`memory.stdout.txt` |
| 空き容量 | 開始時211,578,171,392 B、約197.05 GiB。ローカルLinux filesystem | 30 GBの目安は超過。未受領ZIPの展開・ビルド・全試行の合計必要量は未算定。`disk.stdout.txt`、`disk_final.stdout.txt` |
| GPU / memory | AMD Radeon 840M Graphics、integrated GPU。カーネル報告VRAM 2 GiB、GTT約6.71 GiB | 共有メモリとVRAMは別。LLMの99層offload可否は未検証。`host_facts.json` |
| Driver / Vulkan | amdgpu / Mesa RADV 25.2.8、loader 1.3.275、GPU API 1.4.318 | ホスト・隔離下で `vulkaninfo --summary` ともexit 0。`pci.stdout.txt`、`vulkan_host.stdout.txt`、`vulkan_isolated.stdout.txt` |
| 表示 | Wayland、DISPLAY=:0。隔離下EGLで640×480のGo2画像を生成 | 対話Viewerの表示・終了検収は未実施。`mujoco_passive.json`、`mujoco_passive.png` |
| Python | system 3.12.3。既存conda `ros_ai` / `.venv` / `.venv-ai` は3.10.13 | system Pythonは基準と不一致。既存condaは置換していない。`python_metadata_*.stdout.txt` |
| Git / CMake / C++ | Git 2.43.0、conda CMake 3.26.3、GCC系C++17構文検査exit 0 | 通常PATHにCMakeなし。`git.stdout.txt`、`cmake_conda.stdout.txt`、`cxx17_syntax.*.txt` |
| ROS 2 / DDS | condaのHumble、rclpy 3.3.7、rmw_fastrtps_cpp 6.2.2、Fast DDS 2.6.4、CycloneDDS C 0.9.1 / Python 0.10.2 | `/opt/ros/humble` のAPT構成はない。`ros_package_inventory.json` |
| ROS Control | 既存condaに `controller_manager` package.xmlなし | 第六部基準2.54.4は未充足。Guide Controller固定資産も未受領 |
| MuJoCo | `.venv-ai` のPython 3.17.0 | C++ 3.3.6の標準環境は未構築。`python_metadata_venv-ai.stdout.txt` |
| NumPy / jsonschema | ROS用NumPy 1.26.4、AI用NumPy 2.2.6 / jsonschema 4.26.0 | 第五部のROS用1.21.5、契約用4.23.0と不一致。既存環境をdowngradeしていない |
| 推論 / モデル | Ollama 0.40.10が既存起動中。保存manifestで `qwen2.5:3b`、`qwen3:4b-q4_K_M` を確認 | llama-serverは通常PATHになし。固定Qwen3.5 GGUFはモデル探索範囲内で未発見。`model_inventory.json`、`other_model_inventory.json` |
| 既存Workspace | `~/ros_ai_workspace`、conda `~/miniforge3/envs/ros_ai`、本checkoutと各venv | 読取り参照のみ。既存のbuild/install/venv移植なし |
| 時刻同期 | NTP=yes、NTPSynchronized=yes、systemd-timesyncd active/running、clocksource=tsc | 開始・終了で同じ状態。設定変更なし。`time_status_host*.stdout.txt`、`timesync_service*.stdout.txt` |

sandbox内だけの初回診断ではDNS、netlink、D-Bus、X11へのアクセスが制限された。ホスト側で同じ非管理者ユーザーによる読取り診断を行い、ホストの不足とsandboxの制限を区別した。`ss` のsandbox内出力だけを大学PC全体の状態とは扱っていない。

## 3. 配布物の探索と固定参照の照合

本節の配布物探索は初回診断時点の記録。19:20 JSTに受領したZIPの現況は11節を参照。

利用者の「.env以外だったら自由にみてよい」に基づき、指示書所在の `docs` に加え、本checkout、`~/ros_ai_workspace`、`~/Downloads`、`~/Documents`、`~/Desktop` を深さ7以内・リンク非追跡で探索した。venv、モデル、build/install、ログ等を除外し、ZIP・SHA表・manifest・配布台帳の名前を調べた。全ドライブやD/Fドライブは探索していない。範囲と結果は `E/delivery_search_expanded.json`。

**DTEAM_GO2_STANDARD_Rev1.1.zip、信頼できる別途ZIP SHA-256、第四〜六部の承認済み配布台帳・実行資産は未発見。** 既存の `cyclonedds-11.0.1-backup-20261101.zip` は今回の標準配布物ではなく、採用・展開していない。ZIP自体がないため、SHA照合、`unzip -t`、展開パス/リンク検査、展開後manifest照合はすべてBLOCKED。

以下は指定GitHubから取得し、`rev-parse <ID>^{commit}` で完全一致を確認した。各施工手順・READMEと第三部報告テンプレートを全文確認した。

| 原本 | 固定commit | 施工手順MDの観測SHA-256 |
|---|---|---|
| [第三部](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/08fc7d725a66be8d106b6e7fa6c017e6e2f46817) | `08fc7d725a66be8d106b6e7fa6c017e6e2f46817` | `263f465e9fa66c0a60a8dcd7e34ca58c7f3b32af6a5007d7384fe4c589eb7b1f` |
| [第四部](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/e3ee5add13919c59b279c34d204c16305e9197d6) | `e3ee5add13919c59b279c34d204c16305e9197d6` | `aeb6ba11a29df7410b2541b02737126b2004979e18f5f27b138af3d5fe9c5933` |
| [第五部](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/81dfe3d4e80b1deeb227e0818f675a526822f86a) | `81dfe3d4e80b1deeb227e0818f675a526822f86a` | `d9453f43011e0eca3a02e8b4f01e8698d0a889c46a554a18f81d0b4c384cabad` |
| [第六部](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/a2414dad055b08dec8c53b0b339f858548ca2c01) | `a2414dad055b08dec8c53b0b339f858548ca2c01` | `aefb711a5f46a7695821d70d6f5b8e5f2223b8ccd8d5e15ba52fdad215ed6015` |

第四〜六部の各commitは文書2件のみである。第三部も承認済み標準パッケージ全体ではなく、公開参照内に `SIM_START.sh` / `SIM_STOP.sh` / `SIM_VERIFY.sh`、固定 `tools/r1_drive.py`、共通Schemaはない。`E/tree_part*.txt`、`E/required_entry_inventory.json` を参照。

照合時に判明した版差を未承認の変更で解消していない。

- 公開第三部の `simulation/GO2_VERIFY.sh` は `$HOME/DTEAM_GO2`、`/opt/ros/humble`、`rmw_cyclonedds_cpp` を使用し、専用namespaceの作成は含まない。大学PC指示の標準配置・`rmw_fastrtps_cpp` と異なる。参照SHAは `8e1a30192513a7594bb8f13ffc9eb595cc3cc3a00a2dc48c17a39600ade41a6b`。これを直接起動せず、Rev1.1配布版と承認済み差分での照合待ち。
- 第五部の文書は第四部 `01079e0a59bcef11dc08fd3b0748708a9a964df3` を参照する。これも独立参照 `R/references/part04_linked_from_part05` に取得した。大学PC指定の第四部 `e3ee5add...` を採用原本として維持し、実行資産の対応版は配布台帳待ち。`E/linked_part04_reference.json`。
- 既存 `tools/physical_ai/ros_env.sh` はDomain 42を設定するため今回の試験には使っていない。

## 4. U01〜U07の判定

| 工程 | 調査・参照 | 環境構築 | 正式検収 | 根拠・証拠 |
|---|---|---|---|---|
| U01 現状確認 | PASS | 対象外 | 未検証 | 構成・既存環境・隔離・描画を実測。OS等の基準不一致あり。`E/environment.json`、`host_facts.json`、`isolation_gate.json` |
| U02 承認済み配布物 | BLOCKED | BLOCKED | BLOCKED | 配布物・班の期待SHA・台帳が不足。`delivery_search*.json` |
| U03 第三部 | PASS（原本確認） | BLOCKED | BLOCKED | 固定SDK C++、overlay、Controller、C++ MuJoCo、契約資産が未受領。`required_entry_inventory.json` |
| U04 第四部 | PASS（原本・Linux互換性調査） | BLOCKED | BLOCKED | 第三部依存、L02/L06/L07、観測Simulator、固定runtime・モデル・承認差分が不足 |
| U05 第五部 | PASS（原本・依存差分調査） | BLOCKED | BLOCKED | SCAN_01資産・照合表なし。静止4場面、DetectionResult、更新/失効、実LLMは未試行 |
| U06 第六部 | PASS（原本・時計現況確認） | BLOCKED | BLOCKED | A02/A03_R06資産・台帳なし。非運動P01、静止P02は未試行。正式運動P04は今回の承認範囲外 |
| U07 第七部向け参照 | PASS | 対象外（読取り限定） | 未検証 | 指定4commitを保存し入口・依存を一覧化。`u07_readonly_inventory.json`。統合・実行なし |

## 5. 実施した依存診断

これらは既存環境の可否を調べる診断であり、標準配布物の正式検収ではない。

| 診断 | 対象PCの結果 | 終了コード・証拠 |
|---|---|---|
| 隔離 | PASS。user/net/PID各namespaceがホストと異なる。内側PID 1、NICはloのみ、IPv4/IPv6 default routeなし | 0。`isolation_gate.json`、`ros_diagnostic_retry1/isolation_gate.json` |
| ROS設定 | Domain 1、LOCALHOST_ONLY=1、実RMW=rmw_fastrtps_cpp | `ros_diagnostic_retry1/ros_subscriber_isolated.stdout.txt` |
| SDK import | SDK2 Python 1.0.1のchannel型import成功。参加者・ChannelFactoryは作成せず | 0。`sdk_import_isolated.*.txt` |
| 依存整合 | 既存conda `ros_ai`、既存 `.venv-ai` とも `pip check` 成功 | 各0。`pip_check_ros_ai.*.txt`、`pip_check_venv_ai.*.txt` |
| 汎用ROS通信・初回 | FAIL。Subscriberのログ先作成がPublisherと競合し初期化失敗。Publisherは発見timeout | 各1。`ros_{publisher,subscriber}_isolated.stderr.txt` |
| 汎用ROS通信・修正後 | PASS。ログ先を事前作成。独立2プロセス間でJSON文字列3/3件・原文一致 | 各0。`ros_diagnostic_retry1/`。専用topic `/university_reproduction/diagnostic`、String、RELIABLE / VOLATILE / KEEP_LAST 10 |
| 既存MJCF受動確認 | PASS。Python MuJoCo 3.17.0、nq=19/nv=18/actuator=12、2秒の重力・接触計算が有限、最大接触19 | 0。`mujoco_passive.json`。Controller・技能・DDSなし |
| 隔離描画 | PASS。EGLで640×480の画像出力、pixel std=36.994。隔離下Vulkan照会も成功 | 各0。`mujoco_passive.png`、`vulkan_isolated.*.txt`。対話Viewerは未検証 |
| 回収 | 両診断とも終了時の隔離内子プロセス0・TCP/UDP待受0。ホストの待受集合に追加/削除なし | 0。`isolated_processes_after.json`、`sockets_isolated_after.stdout.txt`、再診断同名ファイル、`cleanup_verification.json` |

受動確認に使った既存モデルのHEADは `1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d`。sceneのSHAは `E/passive_model_source.json` に保存した。同じcommitであっても、未受領の配布台帳・全固定資産の照合済みとはしていない。画像は初期状態の描画であり、固定立位Controllerの成立証拠ではない。

診断用コードは `E/collect_environment.py`、`isolated_diagnostics.py`、`ros_diagnostic.py`。初回ソースと失敗ログも保持した。起動・停止用wrapperや標準資産の模造実装は追加していない。通信再診断は既知のハーネス競合修正後の1回のみ。正式試行を選別してPASSにしたものではない。

## 6. 第三部 ENV-01〜09

| Gate | 判定 | 対象PCの実測と不足条件 |
|---|---|---|
| ENV-01 | BLOCKED | 既存Python 3.10.13/Humble/SDK2 Python 1.0.1のimport・pip checkは成功。APT標準構成・専用環境・全固定版の構築は未実施 |
| ENV-02 | BLOCKED | 公開8commitは一致。Rev1.1 ZIP、RELEASE_MANIFEST.sha256、sources/FIXED_ASSETS.sha256と配布台帳は未受領 |
| ENV-03 | BLOCKED | SDK LowState / ROS LowState / ROS SportModeState各3件の正式試験は0試行。汎用ROS 3件を代用しない |
| ENV-04 | BLOCKED | namespace隔離と受動モデルの12 actuatorは診断PASS。Guide Controller active、12関節状態、odometer/IMUの正式観測は未実施 |
| ENV-05 | BLOCKED | FIXEDSTAND 6秒・最後3秒の水平/Z各0.005 m以下は未計測 |
| ENV-06 | BLOCKED | SIM_VERIFY独立2試行とも未実施。最終X、横偏差、前進時間は測定値なし |
| ENV-07 | BLOCKED | 資産不足により運動試行自体が未実施。中立後立位・終端速度は測定値なし。実試行で立位復帰を観測できない場合は原本通りFAILとする |
| ENV-08 | BLOCKED | 診断の回収は確認済み。正式Simulator停止・再起動後ENV-04の再成立は未実施 |
| ENV-09 | BLOCKED | 原本Schema・意味検査・オフライン19項目・正式5 Topicは未受領/未実施。班の契約承認・担当ノード統合の証拠もなし |

SIM_VERIFYの試行1・2はともに前提不足で未実施。第四部の通常3試行＋拒否試行、第五部の4場面、第六部P01/P02も未実施で、対象PCの正式成功数は0。基準機の値を転記していない。

## 7. 第四部のLinux互換性調査

LinuxでVulkanを使うビルド方法は、指定buildの短縮IDに対応する llama.cpp `59b716523f1ba73be12a9f0f51eb4c072b7fa523` の[公式ビルド文書](https://github.com/ggml-org/llama.cpp/blob/59b716523f1ba73be12a9f0f51eb4c072b7fa523/docs/build.md#vulkan)で確認した。対象PCのVulkan実行環境とC++17は利用可能だが、通常のsystemパスにVulkan開発header、開発用loaderリンク、glslcがない。`pkg-config --modversion vulkan` はexit 1。公式のUbuntu向け依存例は `libvulkan-dev glslc spirv-headers`。導入コマンドは実行していない。

[同commitのserver仕様](https://github.com/ggml-org/llama.cpp/blob/59b716523f1ba73be12a9f0f51eb4c072b7fa523/tools/server/README.md)でcontext、threads、GPU layers、parallel、seed、temperature、生成上限、host/portとthinking制御の項目を確認した。HTTP timeout 80秒とmailboxの整合には配布bridgeの照合が必要。Linux版がWindows基準2.86.0の配布バイナリと等価とは未判定。**Linux native移植の候補を調査した段階で、runtimeの導入・モデル推論・パラメータ変更はしていない。** 原本・bridgeと班が承認した差分の受領後に同じ設定で再検収が必要。

[固定GGUF配布ページ](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/blob/e52a809eba94f740f51bdd80a73f189d06ac9347/Qwen3.5-4B-Q4_K_M.gguf)は約2.71 GB、公開SHA-256は指示の `25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c` と一致する。ファイル本体は取得・照合していない。重み以外のKV cache、runtime、ZIP展開、ビルド、全試行証拠の必要量は未確定。VRAM/GTTの値だけで全層offload成功や80秒以内の応答を保証できない。

文書の取得元・観測ハッシュは `E/linux_runtime_sources.json`、PC側依存は `E/linux_build_prerequisites.json`。第四部PARTIAL / L07-G04 FAIL、第五部のray非交差と安全保証の区別、第六部ACT_01 PARTIAL_VALIDATED / A03総合FAIL（T01 PASS/T02 FAIL/T03 BLOCKED）は基準機の判定として維持する。

## 8. U07: 独立参照の一覧

| 成果・branch | 保存した固定commit | 確認した入口・主要依存 |
|---|---|---|
| 町田VLM `perceptin_machida` | `3722bc092f28de76cc4dfd0d5dd8c04e8230cb46` | `make_code/perception/README.md`、`mode1.py` / `mode2.py` / `mode3.py`、`src/requirements.txt`。PyYAML、pydantic、python-dotenv、SDK/画像、OpenRouter、WebRTC/Open JTalk音声。外部推論を要する実装で今回は実行なし |
| 吉田自然言語/技能 `feature/yoshida-language-actions-v0.3.0` | `dc0dc33998735b4cbe1c4091f0a0d1254633d09b` | `docs/yoshida_language_actions/README_v0_5_0.txt`、`go2_voice_Yoshida.py`（VERSION 0.5.0）、`go2_environment_Yoshida.py`。Ollama、保存済みWhisper、SDK/CycloneDDS、音声関連依存。rule/mockを含め今回は実行なし |
| まゆみUWB `feature/go2-owner-call` | `aa851f6909381f0df96bb12f6629a70efa88577b` | `docs/Go2_UWB呼びかけ機能_調査と実装.md`、`go2_owner_call.py`。SDK2 Python/CycloneDDS、rt/uwbstate。`--dry-run` もDomain 0の実機購読を開始するため実行なし |
| LiDAR `ObjectAvoidanceByLiDAR` | `356e8b718d43df31d0e443e6f9e5f9cd1c00aeba` | `README.md`、`go2_teleop.py`、`go2_lidar_check.py`、`go2_lidar.py`。SDK/CycloneDDS、校正JSON、drive時Linux keyboard。`--check` も実機購読のため実行なし |

参照ファイルのSHA・静的import一覧は `E/reference_manifest.json`、`E/u07_readonly_inventory.json`。第七部の統合、担当割当、共通契約の改訂・採用確定、モデルAPI呼出しは行っていない。本体側Physical Safety、純正回避の有効性、実機の制御周期・応答時間・停止距離はすべて未検証。

## 9. 不足資産と次の最小作業

| 必要なもの | 必要版・照合条件 | 取得先 |
|---|---|---|
| 第三部標準ZIPと別途の期待SHA | `DTEAM_GO2_STANDARD_Rev1.1.zip`、班が案内する64桁のZIP SHA、RELEASE_MANIFEST.sha256、sources/FIXED_ASSETS.sha256 | 大学OneDriveのD班限定共有。利用者/Royから認証済みセッションで受領。共有URL・認証情報は記録しない |
| 第三部の固定ソースと契約 | SDK2 C++、ROS Message overlay、MuJoCo C++3.3.6、Guide Controller `2fb5ca67b2b5e7325baca03cb55553c11218dcf8`、専用環境の定義・入口・19項目の原本テスト | 上記承認済みZIPと固定資産台帳 |
| 固定技能とSchema | `tools/r1_drive.py`: `6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1`。`contracts/Go2_共通インターフェース.schema.json`: `cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe` | 上記ZIP。指示値と配布台帳の両方を照合し、不一致を自動修正しない |
| 第四部実行一式 | 実際のアーカイブ名・採用版・アーカイブ/展開後SHA表、L02/L06/L07、observe/src/config/scene/mesh、bridge、Windows runtimeとバックエンド、対象PC差分 | 班の限定配布台帳とRoy。ZIP名は未提示のため推測しない |
| 固定GGUF | Qwen3.5-4B Q4_K_M、上記SHA。既存の別Ollamaモデルで代用しない | 班指定の正規モデル、または第四部原本記載の固定Hugging Faceページ |
| 第五部実行一式 | SCAN_01 / P01_SCAN_01、L07 bridge、4場面、承認済みハッシュ・PC差分 | 班の限定配布台帳とRoy。jsonschema4.23.0・Humble用NumPy1.21.5との環境分離が必要 |
| 第六部実行一式 | A02固定Adapter、A03_R06 Supervisor/Client/監視/評価、run_acceptance.sh等の採用入口、ハッシュ・PC差分 | 班の限定配布台帳とRoy。P01→P02を優先、正式運動P04には別途Roy承認が必要 |
| 環境差分の承認 | native Ubuntu24.04/conda Humbleからの対応方針、Linux推論/bridge/mailbox、公開GO2_VERIFYとの差異 | 班の承認済み対象PC差分。既存OS・ROSの入替えは行わない |

**次の最小作業は、班の別経路で受け取った第三部ZIPの期待SHA-256を揃えること。** ZIPのローカル保存先と実測SHAは11節に記録済み。期待値の受領後にZIP全体の照合、安全性・CRC検査、同梱原本・台帳の確認を行い、既存環境を保全した新規施工先と差分を確定してP03へ進む。現時点で管理者によるOS/ROS変更やVulkan開発パッケージ導入を先行させる必要はない。

## 10. 保全・終了

`.env` は内容閲覧・コピー・ハッシュ計算の対象から除外した。既存の `make_code/perception/`、モデル、venv、Workspace、Ollama、大学設定を変更していない。ホストのネットワーク・DDS・時刻設定の変更、systemd-timesyncd停止、他者プロセス停止、実機探索・接続・動作指令、外部推論API、GitHub書込みは実施していない。

変更したネットワーク設定は新規namespace内の `ip link set lo up` のみ。ホストroot権限の取得や管理操作はしていない。sandbox外で必要だった読取りと診断は同じ利用者権限で実行した。終了時に各PID 1と全起動子プロセスが終了し、隔離内の子プロセス・待受ソケットは0。読取り可能なホスト `/proc` に所有namespaceの残留は見つからず、ホスト待受集合と同期サービス状態も開始時と一致した。他者プロセスのnamespaceには読取り制限があり、全ホストプロセスを完全監査したとは扱わない。

報告後に実機統合・第七部施工へ進まない。正式起動資産が揃うまでは、今回成功した汎用ROS通信・受動描画までが対象PCで確認済みの範囲である。

## 11. ZIP受領の追補（2026-12-10 19:20 JST）

利用者の連絡に基づいてダウンロードフォルダを確認した。

| 項目 | 実測・現況 |
|---|---|
| ZIP | `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip` |
| サイズ | 296,562,587 B（約282.82 MiB） |
| 実測SHA-256 | `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b` |
| 算出 | `sha256sum -- /home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`、exit 0。確認前後のサイズ・mtime・inodeに変化なし |
| ZIPメタデータ | central directoryを読取り可能。73 entry、すべて `DTEAM_GO2_STANDARD/` 配下。メタデータ上の展開サイズ302,677,054 B |
| 配置先・リンクの予備検査 | 絶対パス・親への逸脱・重複entry・シンボリックリンク・特殊ファイル・暗号化entryは検出なし。展開前の正式検査を完了した判定ではない |
| 承認済み期待SHA | 未受領。実測値を承認済み期待値の代わりにしない |
| 未実施 | ZIPメンバー本文の閲覧、CRC検査、展開、内部manifest照合、ビルド、正式試験。`.env` の内容閲覧なし |
| 現在のGate | U02・ENV-02は期待SHA待ちのBLOCKED。U03以降の正式構築・検収も引き続きBLOCKED |

新規証拠先: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192055+0900_zip_receipt`。`zip_receipt.json`、`zip_members_metadata.json`、`sha256sum.stdout.txt` / `stderr.txt` と独立した `EVIDENCE_MANIFEST.sha256` を保存。初回の証拠とmanifestは変更していない。
