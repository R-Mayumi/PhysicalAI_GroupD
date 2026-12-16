# Unitree Go2 大学PC環境再現 調査・施工報告

> 2026-12-13追記: [第三部native移植の最新結果](docs/university_pc_reproduction/UNIVERSITY_PC_REPRODUCTION_REPORT.md)と[Loop状態](docs/university_pc_reproduction/LOOP_STATUS.md)を参照。本文以下は2026-12-10時点の履歴。追加施工で公式通信・立位・0.5m前進/停止・再起動は成立したが、距離の座標基準とENV-09は未解決。

更新日: 2026-12-10 JST（文書整理 Rev0.2）  
対象ブランチ: `investigate/sim-to-real`  
HEAD: `0b8f1f090250112c9426d79797708abbc0fd8cea`  
施工原本: [大学PC環境再現 Codex施工指示 Rev0.1](<docs/Project 04：Unitree Go2_大学PC環境再現_Codex施工指示.md>)

**総合判定: BLOCKED。現状可能な調査、第三部資産の照合・展開、部分構築、契約試験、受動モデル診断は実施済み。第三部の標準環境全体と正式Simulator検収、第四〜六部の再現は未完了。** 第三部ZIP・期待SHAの受領は完了しており、現在の残件はPC側の依存・構成差と第四〜六部の配布物である。

本更新では保存済み証拠20ファイルを各試行のmanifestと照合し、記述を現時点の判定へ整理した。新しいビルド・運動・モデル推論は実行していない。測定値・成功数は同日の既存証拠に基づき、文書更新時の再測定値とは扱わない。

- [不足物・不明事項・確認先の一覧](docs/university_pc_reproduction/MISSING_ITEMS_AND_OPEN_QUESTIONS.md)
- [起動入口・ログ位置のREADME](docs/university_pc_reproduction/README.md)

## 1. 対象・施工先・証拠

目的はRoyYoの既存成果の大学PC上での再現。対象は第三部〜第六部の環境・可能な仮想検証と、第七部向けの読取り参照まで。実機接続・実機運動・第七部の統合開発は対象外。

| 記号 | ローカル絶対パス | 内容 |
|---|---|---|
| A | `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T183850+0900` | 初回PC診断、固定8 commitの参照、既存環境の隔離診断 |
| Z | `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192055+0900_zip_receipt` | ZIP受領時の実測SHA・メタデータ |
| B | `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build` | 期待値確認後の照合・部分構築・契約試験 |
| G | `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T195010+0900_branch_audit` | 19:50 JST時点の第三〜六部ブランチ調査 |
| D | `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T195949+0900_documentation_update` | 本文書整理、参照証拠の整合性確認、更新文書の写し |

第三部の実施工先は **`B/workspaces/DTEAM_GO2_STANDARD`**。既存checkoutと同名Workspaceを上書きしない独立作業先として、ローカルext4上に配置した。標準例の `$HOME/DTEAM_GO2_STANDARD` と今回の実パスは異なる。第四〜六部の作業環境は未構築。

Bのコマンド・版・終了コードは `B/evidence/commands.jsonl`、各結果は同ディレクトリの `*.stdout.txt` / `*.stderr.txt`。各作業先の `EVIDENCE_MANIFEST.sha256` と `MANIFEST_VERIFICATION.json` に整合性確認を保存した。過去の証拠・写し・manifestは更新で上書きしていない。

OneDriveの報告提出用作業フォルダは未確認。報告と証拠は上記ローカルに保存し、外部共有・コピーはしていない。生ログ・画像・PCAP・参照ソースの自動共有も行っていない。

## 2. PCの実測構成と標準との差

以下は初回診断の実測。証拠は `A/evidence`。RAM16 GB・空き30 GBは第三部の推奨目安であり、第四〜六部を含めた容量保証ではない。

| 項目 | 対象PC | 標準との差・証拠 |
|---|---|---|
| OS / CPU architecture | native Ubuntu 24.04.5 LTS、Linux 7.0.0-38-generic、x86_64 | 基準Ubuntu22.04と異なる。Windows/WSLは非該当。`os.stdout.txt`、`kernel.stdout.txt` |
| CPU | AMD Ryzen AI 5 340、6 core / 12 thread | `cpu.stdout.txt` |
| RAM | OS認識14,403,366,912 B（約13.41 GiB）、初回available約7.16 GiB | 認識容量は推奨16 GBを下回る。`memory.stdout.txt` |
| Storage | 初回空き211,578,171,392 B（約197.05 GiB）、ローカルext4 | 全配布物・build・全試行証拠の総必要量は未確定。`disk.stdout.txt`、`disk_final.stdout.txt` |
| GPU | AMD Radeon 840M、integrated GPU、VRAM報告2 GiB、GTT約6.71 GiB | VRAMと共有メモリを区別。固定LLMの搭載・性能は未検証。`host_facts.json` |
| Driver / Vulkan | amdgpu、Mesa RADV25.2.8、loader1.3.275、GPU API1.4.318 | ホストと隔離内でVulkan照会exit0。`vulkan_host.stdout.txt`、`vulkan_isolated.stdout.txt` |
| Display | Wayland / DISPLAY=:0。隔離内EGL描画成功 | 対話Viewerの表示・終了は未検証。`mujoco_passive.json` |
| Python | system3.12.3、既存condaおよび新規venv3.10.13 | 基準Python3.10を新規venvで使用。system Pythonは置換していない |
| Git / CMake / compiler | Git2.43.0、condaのCMake3.26.3、system GCC/G++13.3.0 | 通常PATHにCMakeなし。基準GCC11.4との差で付属ソースにエラーあり |
| ROS / DDS | conda Humble、rclpy3.3.7、rmw_fastrtps_cpp6.2.2、Fast DDS2.6.4、Cyclone C0.9.1 / Python0.10.2 | APT版 `/opt/ros/humble` はない。`ros_package_inventory.json` |
| ROS Control | 選択したconda underlayにController Manager等なし | `B/evidence/controller_prerequisites.json` |
| Python依存 | ROS用NumPy1.26.4。新規SDK用NumPy2.2.6、MuJoCo3.17.0、契約用jsonschema4.23.0 | 第五部基準ROS用NumPy1.21.5は未充足。新規venvの固定lockは一致 |
| 推論 / 既存モデル | Ollama0.40.10、manifestでqwen2.5:3bとqwen3:4b-q4_K_Mを確認 | 指定Qwen3.5 GGUFは探索範囲内で未発見。llama-serverは通常PATHになし |
| 時刻同期 | NTP=yes、NTPSynchronized=yes、systemd-timesyncd active/running、clocksource=tsc | 施工終了時も状態一致。停止・設定変更なし |

既存の `~/ros_ai_workspace`、`~/miniforge3/envs/ros_ai`、本checkoutの各venv・モデル・Ollamaを保全した。sandboxではDNS・netlink・D-Bus・X11への制限を確認し、必要な読取り・ビルド診断を同じ利用者権限のホスト側で実施した。sandboxだけの観測をホスト全体の状態とは扱っていない。

## 3. 取得元・固定版・資産の照合

### 3.1 施工原本と現在のブランチ

Repositoryは `https://github.com/R-Mayumi/PhysicalAI_GroupD`。各施工原本・READMEと第三部報告テンプレートを全文確認し、既存checkoutとは独立した参照用repositoryに保存した。

| 部分 | 指示書の固定commit | 19:50 JSTのブランチ先端・内容 |
|---|---|---|
| 第三部 | `08fc7d725a66be8d106b6e7fa6c017e6e2f46817` | 一致。324 entry、既存コード・simulation・vendor・文書等 |
| 第四部 | `e3ee5add13919c59b279c34d204c16305e9197d6` | 一致。READMEと施工手順MDの2ファイル |
| 第五部 | `81dfe3d4e80b1deeb227e0818f675a526822f86a` | 一致。READMEと施工手順MDの2ファイル |
| 第六部 | `a2414dad055b08dec8c53b0b339f858548ca2c01` | 一致。READMEと施工手順MDの2ファイル |

観測SHA-256・Git blob IDは `A/evidence/reference_manifest.json`。現在ブランチの確認は `G/evidence/branch_asset_audit.json`、remote head一覧、UTF-8の全パス一覧に保存した。調査対象は当該4ブランチ先端のtree。

第三部ブランチには `simulation/GO2_VERIFY.sh`、`go2_joint_ab.py`、`verify_sdk.py` / `verify_ros.py` 等がある。ただし `SIM_START/STOP/VERIFY.sh`、固定技能、共通Schema、標準再現用bundle一式は当該treeにない。これらは受領ZIPから供給された。第四〜六部の当該treeには実行本体がなく、各READMEは班の限定共有からの別途受領を案内している。OneDrive内の実格納先・配布済みであることまでは確認していない。

### 3.2 第三部の受領ZIP

- 保存先: `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`
- サイズ: 296,562,587 B。
- SHA-256: `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b`
- 期待値の確認元: 利用者が配布元の値との一致を会話で確認。実測値だけを承認値として採用したものではない。`B/session.json`。
- `sha256sum --strict -c`、`unzip -t`、73 entryのパス・リンク・種別・重複等の検査に成功し、新規施工先に展開。
- release manifest72件、FIXED_ASSETS33件、RUNTIME_ENTRIES17件を照合。施工後にも全件一致。`B/evidence/*manifest_final.stdout.txt`。

固定checkoutは同梱bundleから展開し、完全HEADを照合した。共同Repoに適用した差分は配布手順指定の `evidence/S04/path_patch.diff` のみ。未採用の提案patchは適用していない。

| 固定資産 | 版・commit |
|---|---|
| 共同Repo / R7 | `c77e5e04d171948858ed5912216bacb43537a41e` |
| Unitree ROS2 | `668d1ec5a05d1c38d3306bdca7d59f2ba3581a88` |
| Unitree MuJoCo / Go2モデル | `1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d` |
| Unitree SDK2 C++ | `b7fec6020eb93d4c059a6edf19905e12a75a8d3d` / 2.0.0 |
| Guide Controller | `2fb5ca67b2b5e7325baca03cb55553c11218dcf8` |
| SDK2 Python公式ソース | `814556d15970dd2ecf1c9984e845ca02ab07e206` / 1.0.1 |
| MuJoCo C++ | 3.3.6、同梱公式アーカイブSHA `049204172901afad251070385a6badf46d795ebe47403d093f8469557eeeab5a` |
| 固定技能 `tools/r1_drive.py` | 大学指示・台帳のSHA `6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1` と一致 |
| 共通Schema | 大学指示・台帳のSHA `cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe` と一致 |

元の取得URL・ライセンス・アーカイブSHAは受領物の `evidence/S02/source_manifest.tsv`、対象PCの照合結果は `B/evidence/materialized_sources.json`。元PCのbuild/install/venvは移植せず、各ソースと生成先を分けた。

## 4. U01〜U07の現在の判定

PASSは記載された範囲に限る。構築、単体・試験用ノードの成功、正式検収を別々に判定する。

| 工程 | 調査・配置 | 構築・実行 | 正式検収・残件 |
|---|---|---|---|
| U01 現状確認 | PASS。PC・版・既存環境・隔離・表示を調査 | 隔離、Vulkan、受動描画の診断PASS | 標準適合を意味しない。構成差あり |
| U02 配布照合 | 第三部PASS。第四〜六部は未受領でBLOCKED | 第三部の展開・固定ソース配置PASS | 全部の配布受領という意味でのU02はBLOCKED |
| U03 第三部 | PASS。固定ソース・技能・Schema・入口を配置 | SDK C++配置・Python・契約試験PASS。ROS overlay/C++ Simulator互換ビルドFAIL | 標準環境全体、Guide、正式通信・立位・歩行はBLOCKED |
| U04 第四部 | 原本・Linux互換性調査PASS。実行本体未受領 | BLOCKED。第三部依存、L02/L06/L07、runtime・モデル・差分不足 | 通常3試行＋拒否試行は未実施 |
| U05 第五部 | 原本・依存差調査PASS。実行本体未受領 | BLOCKED。SCAN_01、bridge、対応環境不足 | 4場面・検出送受信・失効・実LLMは未実施 |
| U06 第六部 | 原本・時計の読取り確認PASS。実行本体未受領 | BLOCKED。A02/A03_R06と第三部依存不足 | 非運動P01・静止P02未実施。正式運動P04は別途Roy承認 |
| U07 第七部向け参照 | 指定4 commitの保存・README/依存/入口一覧化PASS | 読取りのみ。実行・統合・採用判断なし | 実機安全性は未検証 |

## 5. 実施結果と失敗の証拠

| 工程・試験 | 対象PCの結果 | 証拠 |
|---|---|---|
| SDK2 C++ | configure/build/installともexit0。新prefixに配布SDKライブラリ・DDS・header・CMake packageを配置 | `B/evidence/cxx_sdk_*.txt`、`cpp_sdk_outputs.json`。全ライブラリをソース再コンパイルした意味ではない |
| SDK/MuJoCo専用venv | PASS。新規go2_sim、固定20 packageと公式SDK1.0.1、pip check/import成功 | `B/evidence/lock_comparison_go2_sim.json`、`new_sdk_import_isolated.stdout.txt` |
| 契約専用venv | PASS。新規go2_contract、jsonschema4.23.0等の固定6 package、pip check成功 | `B/evidence/lock_comparison_go2_contract.json` |
| 原本契約テスト | PASS、19/19、exit0。Schema原本・意味検査コードを変更せず実行 | [結果](artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/evidence/offline_contract_19.stdout.txt) |
| 原本5 Topic試験 | PASS。独立2プロセス、各Topic正常/不正1件ずつ、計10/10原文・SHA一致。正常受理・不正拒否 | [照合結果](artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/evidence/contract_check_compatibility.stdout.txt)、`contract_transport_compatibility/` |
| ROS設定・隔離 | user/net/PIDを分離、内側PID1、loのみ、IPv4/IPv6 default routeなし。Domain1 / LOCALHOST_ONLY=1 / rmw_fastrtps_cpp | `B/evidence/contract_transport_compatibility/isolation.json`。String、RELIABLE/VOLATILE/KEEP_LAST10 |
| 新規venvの受動モデル | PASS。同梱固定モデル、MuJoCo Python3.17.0、12 actuator、2秒の有限な受動演算、640×480 EGL描画 | `B/evidence/fresh_passive.json` / PNG。Controller/DDSなし。画像や12 actuatorを固定立位の証拠にしない |
| C++ Simulator | FAIL、exit2。GLFW header不足、付属jstest.ccのuint8_t未宣言をGCC13が検出 | [失敗ログ](artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/evidence/sim_cxx_build.stderr.txt)。固定ソースの修正なし |
| ROS Message overlay | sandboxはCMake開始前の環境収集でtimeout、exit124。別build/install先でホスト利用者権限による1回の診断を行い、rosidl_generator_dds_idl不足でexit1 | [失敗ログ](artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/evidence/ros_overlay_compatibility_host.stderr.txt)。生成完了0 package |
| 標準ROS入口・Guide | env/ros.shはAPT Humble/overlay不足でexit1。GuideはROS Control等の前提不足によりビルド・ロード未実施 | `B/evidence/standard_ros_entry_preflight.stderr.txt`、`controller_prerequisites.json` |
| 回収・保全 | 隔離試験の終了後に子プロセス0・TCP/UDP待受0。施工先に対応する所有プロセス残留0。ホスト待受・同期状態が初回と一致 | `B/evidence/cleanup_verification.json`。施工終了時の確認 |

venvは既存condaのPython3.10.13を基底interpreterとして新規作成し、既存site-packagesを共有していない。新規依存は配布手順で指定されたPyPI・固定lockから導入した。ROS試験は既存conda Humble上で配布原本のcontract_probe.pyを変更せず実行した互換性確認で、APT版標準環境の成立とは区別する。

初回診断では汎用ROS通信のログ先同時作成が競合し、Subscriber初期化とPublisher発見が失敗した。診断ハーネスのログ先を事前作成する修正後、別証拠先で1回のみ再診断して3/3件一致した。初回失敗とソースは `A/evidence`、修正後は `A/evidence/ros_diagnostic_retry1` に保全。正式試行の選別・閾値変更・無制限再試行はしていない。

## 6. 第三部ENV-01〜09と正式試行

| Gate | 判定 | 実測・不足条件 |
|---|---|---|
| ENV-01 | BLOCKED | 新規Python3.10.13・公式SDK1.0.1・固定lock・import/pip checkはPASS。APT Humble、Message overlay、Controller依存が未成立 |
| ENV-02 | PASS | ZIP、全指定manifest、5固定checkout、技能・Schemaの大学指示SHAが一致 |
| ENV-03 | BLOCKED | SDK LowState、ROS LowState、ROS SportModeState各3件の正式試験は0試行。汎用ROS/契約試験で代用しない |
| ENV-04 | BLOCKED | 隔離と受動モデルは確認済み。Controller active、12関節状態、有限odometer/IMUの正式観測は未実施 |
| ENV-05 | BLOCKED | FIXEDSTAND6秒、最後3秒の水平/Z各0.005m以下は未計測 |
| ENV-06 | BLOCKED | SIM_VERIFY独立2試行未実施。世界X0.50〜0.53m、横偏差0.10m以下、前進8秒以内は測定値なし |
| ENV-07 | BLOCKED | 前提不足で運動試行自体を実施していない。中立後立位・終端1秒の最大水平速度0.01m/s以下は未計測。実試行で立位復帰が観測できなければ原本通りFAIL |
| ENV-08 | BLOCKED | 診断の回収はPASS。正式Simulatorの停止・再起動後ENV-04再成立は未実施 |
| ENV-09 | BLOCKED | 原本19/19、試験用5 Topic・10/10はPASS。班の契約承認・実担当ノード間統合の証拠が未確認で、試験用ノード結果を統合成功にしない |

| 正式試行 | 計画・基準 | 対象PC結果 |
|---|---|---|
| 第三部GO2_VERIFY | 3種の状態を各3件以上 | 未実施、BLOCKED |
| 第三部通常起動・停止 | Controller active、固定立位、鮮度・回収 | 未実施、BLOCKED |
| 第三部SIM_VERIFY 1・2 | 独立2試行、距離・停止・立位・回収 | ともに未実施、測定値なし |
| 第四部 | 独立3試行＋拒否試行、閉ループ3回中2回以上 | すべて未実施、BLOCKED |
| 第五部 | NO_HIT、正面HIT、側方HIT、欠測UNKNOWN、World State更新・0.6秒失効、実LLM出力 | すべて未実施、BLOCKED。前進提案は実行対象外 |
| 第六部 | 非運動P01→静止P02 | ともに未実施、BLOCKED。A02非運動応答も未取得 |
| 第六部正式運動P04 | 別途Roy承認と先行条件成立が必要 | 未実施。今回の承認範囲外 |

基準機の第四部PARTIAL / L07-G04 FAIL、第六部ACT_01 PARTIAL_VALIDATED / A03総合FAIL（T01 PASS、T02 FAIL、T03 BLOCKED）は維持する。これらは大学PCの測定結果ではない。ray非交差を回廊全体の安全保証にせず、本体側Physical Safety・純正回避・実機停止距離等は未検証。

## 7. 第四部互換性と原本間の不明点

指定buildの短縮IDに対応するllama.cpp `59b716523f1ba73be12a9f0f51eb4c072b7fa523` の[公式ビルド文書](https://github.com/ggml-org/llama.cpp/blob/59b716523f1ba73be12a9f0f51eb4c072b7fa523/docs/build.md#vulkan)と[server仕様](https://github.com/ggml-org/llama.cpp/blob/59b716523f1ba73be12a9f0f51eb4c072b7fa523/tools/server/README.md)を参照保存した。Linux Vulkanのビルド手順・設定項目の調査までで、Windows基準2.86.0との等価性は未判定。通常のsystemパスでVulkan開発header/loaderリンク/glslcが不足し、pkg-config照会はexit1。Vulkan実行環境の成功とは別の条件である。

固定モデルはQwen3.5-4B Q4_K_M。原本の[固定配布ページ](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/blob/e52a809eba94f740f51bdd80a73f189d06ac9347/Qwen3.5-4B-Q4_K_M.gguf)の公開SHAは指示値 `25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c` と一致することを調査したが、本体の取得・ローカル照合・推論は未実施。既存の別Ollamaモデルで代用していない。

維持する基準設定はcontext4096、threads5、GPU layers99、parallel1、temperature0、seed42、生成上限140、HTTP timeout80秒、thinking無効、127.0.0.1:19677と試行別mailbox。GPU/RAMの数値だけで固定設定の搭載・応答時間をPASSにしない。Windows基準からLinux runtime/bridgeへ移す場合は承認済み差分と再検収が必要。

次の原本差も未解決として記録した。詳細と確認先は別紙Q-01〜Q-04。

- R7公式入口のROS側はrmw_cyclonedds_cppだが、大学PC指示U01はrmw_fastrtps_cppを指定する。未変更の正式入口を条件不一致のまま実行していない。
- 第五部文書が参照する第四部commitは `01079e0a59bcef11dc08fd3b0748708a9a964df3`、大学PC指定は `e3ee5add13919c59b279c34d204c16305e9197d6`。両方を読取り保存したが、実行資産の対応版は配布台帳待ち。

証拠は `A/evidence/linux_runtime_sources.json`、`linux_build_prerequisites.json`、`linked_part04_reference.json`。

## 8. U07の独立参照

| 成果 / branch | 保存した固定commit | 読取り確認した入口・主要依存 |
|---|---|---|
| 町田VLM / perceptin_machida | `3722bc092f28de76cc4dfd0d5dd8c04e8230cb46` | make_code/perceptionのREADME・mode1/2/3・requirements。PyYAML、pydantic、SDK/画像、OpenRouter、WebRTC/Open JTalk |
| 吉田自然言語/技能 / feature/yoshida-language-actions-v0.3.0 | `dc0dc33998735b4cbe1c4091f0a0d1254633d09b` | README_v0_5_0、go2_voice_Yoshida.py（0.5.0）、go2_environment_Yoshida.py。Ollama、Whisper、SDK/CycloneDDS |
| まゆみUWB / feature/go2-owner-call | `aa851f6909381f0df96bb12f6629a70efa88577b` | go2_owner_call.py、UWB調査文書。SDK/CycloneDDS、rt/uwbstate。dry-runも実機購読を始めるため実行なし |
| LiDAR / ObjectAvoidanceByLiDAR | `356e8b718d43df31d0e443e6f9e5f9cd1c00aeba` | README、go2_teleop.py、go2_lidar_check.py、go2_lidar.py。SDK、校正JSON、keyboard。checkも実機購読のため実行なし |

保存先は `A/references/{machida,yoshida,uwb,lidar}`、観測SHAと静的importは `A/evidence/reference_manifest.json` / `u07_readonly_inventory.json`。指定固定時点の読取り参照であり、最新コードの採用・merge・担当割当・契約変更・モデルAPI呼出しはしていない。

## 9. 不足・不明事項と再開順序

[不足物・不明事項一覧](docs/university_pc_reproduction/MISSING_ITEMS_AND_OPEN_QUESTIONS.md)に、PC側依存、未受領配布物、取得元、版、確認先、再開条件をまとめた。第三部ZIPやjsonschema4.23.0等の完了済み項目を再要求しない。

1. 第三部のunderlay・compiler・依存供給を確定する。現PCの既存環境を保全し、構成差を記録する。管理者操作・大学設定変更が必要なら操作と影響を具体化して個別承認を得る。
2. 必要な依存が揃った部分からROS Message、C++ Simulator、Guideを構築する。技能・Schema・隔離・閾値を変更しない。
3. RMWの原本差を確認し、隔離・描画を事前検査して公式通信、通常立位・停止・回収、SIM_VERIFY独立2試行を順に実施する。
4. 第四〜六部の限定配布物・台帳・SHA・PC差分を受領・照合し、それぞれの依存と範囲で進める。第六部は非運動P01→静止P02を優先する。
5. ENV-09の班承認・担当統合が未成立ならBLOCKEDを維持する。第六部P04や実機・第七部施工へ自動で進まない。

## 10. 保全・終了確認

施工終了時に所有プロセス・隔離内待受を回収し、ホスト待受と時刻同期状態が初回と一致することを確認した。ホストの全他者プロセスのnamespaceには読取り制限があり、全ホスト監査を完了したとは扱わない。

既存checkoutのbranch/HEAD、大学・他メンバーの資産、venv、モデル、Ollama、ネットワーク・DDS・時刻設定を保全した。ホスト管理者権限の取得、systemd-timesyncd停止、他者プロセス停止、D/Fアクセス、実機探索・接続・指令、外部推論API、GitHub pushは実施していない。`.env` の内容を閲覧・コピー・ハッシュ計算していない。変更したネットワーク設定は専用namespace内のlo upのみ。

通常起動用wrapperを新設していない。診断用ソースと失敗ログは各試行のevidenceに保存した。リポジトリの既存追跡ファイルに対する変更は証拠保存先を除外する.gitignoreの1行のみで、本報告・README・不足事項文書を追加・更新した。

過去の証拠時点の写しは各作業先に保持し、本更新の写しと参照証拠の照合記録はDへ保存する。OneDrive提出先が指定されるまでローカル絶対パスで報告し、生ログ等を勝手に共有しない。
