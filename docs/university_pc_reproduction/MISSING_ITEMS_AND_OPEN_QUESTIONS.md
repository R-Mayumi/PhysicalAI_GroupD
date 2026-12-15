# Unitree Go2 大学PC再現 不足物・不明事項一覧

**追加監査:** [調査漏れと補修結果](RECREATE_SIM_20261215_AUDIT.md)。通常STOP・終了済みLLM判定・HTTP異常本文・総期限の不備はR2で修正。前回P02の開始前NTP/独立事前指紋、窓に限定したCPU時系列は採取していない。今後のP02では64指紋と同期状態を前後採取するが、過去の記録不足を遡及的にPASSにはしない。R2の認知/知覚全工程とP02実停止、N01本体の検収は未実施。

更新: **2026-12-15 JST**。[最新のL13〜L23報告](RECREATE_SIM_20261215_REPORT.md)。第四〜六部の実行資産は受領・照合・Native施工済みで、以下の12月13日以前の「未受領」は歴史記録。

| 現在の残件 | 実測・再開条件 |
|---|---|
| 第四部L18不合格 | 初回最終ΔX0.499826m、下限より0.174mm不足。停止・立位は成立。後続運動2件を中止し、固定技能・閾値を保全。再試行で合格を選ばない |
| 第五部L20出力未完了 | 4場面連携は成立。A〜Cは前進提案、Dは固定140tokenで打切り。rawを保全し、Prompt/APIを変えて合格にしない |
| 第六部正式P04 | 現地P01/P02 PASS。Royの別途明示承認が未受領。承認範囲記録後に正式用path/freeze・時計/回廊/停止経路を再照合し、T01から順次実施する |
| ENV-09 | 班の契約承認・実担当ノード統合証拠が必要。今回のfixtureや第六部試験だけで代替しない |
| N01への移設 | 可搬入力・lock・source・patchと新root配置試験は整備済み。N01本体での実ビルド・ABI/GPU/性能検収は未実施 |

旧R2-Q01の座標基準は、新指示の開始位置基準ΔXにより解決済み。第四部L07-G04の自然言語禁止/完了goal再入の既知FAIL、第六部N02のPARTIAL_VALIDATED/A03 FAILは保持する。Go2実機や第七部は今回の対象外。

以下は**2026-12-13以前**の記録。現在の未解決として読み替えない。

更新: 2026-12-13 05:41 JST / 現在の対象: sim-to-real Rev0.2の第三部L01〜L12

**前回M-01〜M-05の第三部native移植上の依存は解消し、公式通信・立位・前進/停止・再起動まで動作確認済み。** Ubuntu22.04/APT標準に一致したという意味ではない。第三部ZIPの再取得やOS/ROS入替えは不要。[最新報告](UNIVERSITY_PC_REPRODUCTION_REPORT.md) / [Loop状態](LOOP_STATUS.md)。

| ID | 現在の未解決事項 | 実測・必要な回答 | 再開条件 |
|---|---|---|---|
| R2-Q01 | L10「最終世界X」の座標基準と固定技能ΔX判定の差 | 配布検収器2/2 PASS、移動量0.503088/0.512475m。絶対終端X0.435176/0.445203m。利用者へ絶対Xか移動量ΔXか確認中 | 回答/配布元の適用根拠を記録する。回答までは絶対座標条件のFAILを保持。固定技能や閾値を無断で変更しない |
| R2-Q02 | ENV-09のD班契約承認・実担当ノード統合 | 最終native構成でも原本19/19、試験用5 Topic/10件はPASS。承認済みSchema版と実担当ノード版の統合証拠なし | 班/契約管理担当の承認証拠と実担当ノードの統合結果を受領・確認。試験用nodeの成功で代用しない |

旧Q-01のnative移植許可・旧Q-02のRMW別運用は、利用者指定のRev0.2に基づいて具体化して実測した。R7=Cyclone、Controller/契約=Fast DDSを別セッションで使用。元のUbuntu22.04/APT環境の構築を今回の成功と取り違えない。

第四〜六部の限定資産A-01〜A-06、対応版Q-03〜Q-05、OneDrive提出先Q-07は本12 Loopの対象外のまま。新しいZIPは14指示文書で、第四〜六部の実行資産を含んでいない。不要なLLM/model取得や外部推論はしていない。

具体的な確認文（未送信）:

> L10は「最終世界X0.50〜0.53m」、同梱固定技能/検収器は開始位置からのΔXを判定しています。大学PCでは2回ともΔX約0.50〜0.51m、物理立位復帰・停止・鮮度・回収は成立しましたが、絶対終端Xは約0.44mです。正式な距離の座標基準と、固定技能/検収器に対する適用根拠をご確認ください。

証拠: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/evidence/l10_pair_summary.json`。入力原本と失敗を含む全ログを保全。現在は所有process/待受を回収済み。

## 2026-12-10時点の調査記録

以下は旧時点の残件と第四〜六部の資産区分。第三部のM-01〜M-05/Q-01/Q-02を現在の未解決として読み替えない。


更新日: 2026-12-10 JST  
対象: `investigate/sim-to-real`、大学PC指示Rev0.1の第三部〜第六部  
対応する[調査・施工報告](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md) / [起動入口README](README.md)

**現在の再開条件は、第三部のPC側依存・構成差の解消と、第四〜六部の限定配布物の受領である。第三部ZIPと期待SHAは受領・照合済み。Go2実機は今回不要で、接続・探索・指令は対象外。**

本書は「PCに導入する依存」「班から受領するファイル」「配布元・適用条件が不明な事項」「資産受領後に測定する事項」を区別する。未受領という記述は配布物が存在しないことを意味せず、OneDriveの実際の格納先・配布済みであることは未確認。

## 1. 受領・確認済みのもの

| 項目 | 確認結果 |
|---|---|
| 第三部ZIP | `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`。296,562,587 B |
| 第三部ZIPの期待SHA | 利用者が配布元との一致を確認。`a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b` |
| ZIP・内部manifest | CRC検査、展開パス/リンク検査、release72件・固定資産33件・実行入口17件の照合が成功 |
| 第三部ソース・入口・契約 | 同梱bundleから固定5 checkoutを配置。固定技能・原本Schema・Guideソース・MuJoCo C++3.3.6のアーカイブも受領済み |
| SDK2 C++配置 | 新prefixへのconfigure/build/install成功。SDK/DDSライブラリ、header、CMake packageを配置 |
| Python専用環境 | 新規go2_sim（固定20 package＋公式SDK1.0.1）、go2_contract（jsonschema4.23.0等6 package）。lock・pip check・importが成功 |
| 契約・受動診断 | 原本契約19/19、試験用5 Topic・10/10原文一致/正常受理/不正拒否、受動モデル演算・描画に成功 |
| 参照文書・ブランチ | 第三〜六部の施工原本と指定8 commitを保存。19:50 JSTの4ブランチ先端も原本commitと一致。第四〜六部のtreeは各2文書のみ |

これらの再取得や、既存のbuild/install/venvの丸ごと移植を求めているわけではない。作業先は報告書のB、証拠は `B/evidence`。正式なController立位・歩行検収はまだ成功していない。

## 2. PC側で不足を確認した依存

以下はOneDrive内のファイル名を探す項目ではなく、採用する構成の公式パッケージ・承認済み依存を用いてPCの独立作業先で整備する項目。現PCはUbuntu24.04・conda Humbleで、標準はUbuntu22.04・APT Humble。既存環境の入替えや管理設定変更は行っていない。

| ID | 不足・差異 | 影響する工程 | 必要な対応・確認先 |
|---|---|---|---|
| M-01 | 標準APT Humble underlayと配置がない。system Pythonは3.12、専用venvは3.10.13 | 第三部標準入口、Message/Controller、第四〜六部の参照 | 標準環境を独立に用意するか、現構成の適用方法・差分を確定する。配布担当に想定構成を確認。大学設定や管理者操作が必要ならPC管理者と利用者へ操作を具体化 |
| M-02 | `rosidl_generator_dds_idl` が選択underlayにない | Unitree ROS Message overlay | 固定unitree_apiのCMakeがexit1で停止。採用構成に対応する依存を供給し、固定生成処理を保持して再ビルドする |
| M-03 | `ros2_control`、`controller_manager`、`controller_interface`、`hardware_interface`、`joint_state_broadcaster`、`imu_sensor_broadcaster`、`backward_ros`、`xacro` がない | Guide Controllerと仮想立位・歩行 | 配布基準Controller Manager/ros2_controlは2.54.4。対応する依存一式を整備し、固定Guideを対象PCでビルドする。ソース自体の欠品ではない |
| M-04 | system側に `libglfw3-dev`、`libyaml-cpp-dev`、`libboost-program-options-dev`、`libfmt-dev`、`libeigen3-dev` がない | MuJoCo C++ Simulator/Guideのビルド | GLFW header不足を実測。基準はGLFW3.3.6、yaml-cpp0.7.0、Boost1.74、fmt8.1.1、Eigen3.4系。現condaのBoost1.78等との版差を扱い、採用環境に対応する依存を整備 |
| M-05 | 基準GCC11.4と現行GCC13.3の差。付属jstest.ccでuint8_t未宣言エラー | C++ Simulatorの配布手順通りのビルド | compiler整合または固定原本を保全した互換差分の扱いを確認する。ソースを自動修正して標準再現済みとはしない |
| M-06 | ROS用NumPyは1.26.4、第五部基準は1.21.5 | 第五部のROS/Perception環境 | 承認済み依存・対象PC差分で環境を分離して整合を確認する。SDK用NumPy2.2.6や既存環境を一括downgradeしない |
| M-07 | systemのVulkan開発header/loaderリンク・glslcが不足。実行時のVulkan照会は成功済み | Linux nativeの推論runtimeをビルドする場合のみ | 構成決定後にlibvulkan-dev、glslc、spirv-headers等の必要版を確認する。Windows配布runtimeを使用する場合の必須導入とはしていない |

M-02の実測失敗は `B/evidence/ros_overlay_compatibility_host.stderr.txt`、M-03は `controller_prerequisites.json`、M-04/M-05は `sim_cxx_build.stderr.txt`。不足パッケージをUbuntu24.04へ無条件にAPT導入するコマンドは提示・実行していない。まず適用環境を決め、必要な操作・版・影響を確定する。

## 3. OneDrive等の班の限定共有から受領するもの

「実行資産」はRoyYo側で作成・検証した再現用のソース、設定、scene/mesh、bridge、起動・停止・検収スクリプト等の一式を指す。L02/L06等は実装を識別する名前で、アーカイブ名と同じとは限らない。第四〜六部の正式なZIP名・共有フォルダ名は文書に示されておらず、推測していない。

| ID | 対象・内容 | 探す目印 | 現状・取得/確認先 |
|---|---|---|---|
| A-01 | 第四部の認知層L02/L06/L07、観測SimulatorのCMake/src/config/scene/mesh、Windows/WSL bridge、起動・停止・検収一式 | `L02`、`L06`、`L07`、`observe/CMakeLists.txt`、`PROTOTYPE_START.ps1`、`PROTOTYPE_VERIFY.ps1`、`PROTOTYPE_STOP.ps1` | 未受領。Roy/配布担当、大学OneDriveのD班限定案内。実格納先・配布状況は不明 |
| A-02 | 第五部SCAN_01、静止7方向測距・4場面、DetectionResult/World State/LLM連携、対応L07 bridge | `P01_SCAN_01`、`L07_PROTOTYPE`、`P01_START.ps1`、`SCAN_01.sh` | 未受領。Roy/配布担当、D班限定共有。Guideや走行入口を代用しない |
| A-03 | 第六部A02固定Adapter、A03_R06採用Supervisor/Client/監視/状態記録/回収/評価、非運動P01・静止P02の手順 | `A02`、`A03_R06`、`run_acceptance.sh`、`run_trial.sh`、`supervisor.sh`、`lifecycle.sh`、`verify_formal.py` | 未受領。Roy/配布担当、D班限定共有。第三部の距離技能だけでは代替できない |
| A-04 | 各部の採用版・全ファイル一覧・配布台帳、アーカイブの正式SHA、展開後SHA表、依存表、対象PCへの配置差分 | 台帳、manifest、SHA-256表、配置/可搬化差分 | 第四〜六部は未受領。配布担当から資産と対応づけて受領する。自身の計算値を承認値にしない |

GitHub側は2026-12-10 19:50 JST時点で確認済み。第三部は既存コードを含むが標準再現一式はZIP供給、第四〜六部の各先端treeはREADMEと施工MDの2ファイルのみだった。証拠は報告書Gの `evidence/branch_asset_audit.json`。ブランチに見つからないことから、OneDriveへアップロード済みであるとは推定しない。

## 4. OneDriveへの同梱か別取得かを確認するもの

| ID | 対象 | 固定条件・取得候補 | 未確認事項 |
|---|---|---|---|
| A-05 | llama-server本体・同梱Vulkanバックエンド | Windows基準2.86.0、観測build59b7165 | 配布元、承認済みバイナリ/依存のSHA、OneDriveへの同梱範囲。Linux版を使う場合はQ-03の条件 |
| A-06 | Qwen3.5-4B Q4_K_MのGGUF本体 | SHA `25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c`。原本の[固定Hugging Faceページ](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/blob/e52a809eba94f740f51bdd80a73f189d06ac9347/Qwen3.5-4B-Q4_K_M.gguf)が取得候補 | OneDrive同梱か別取得か。ローカルの取得・照合は未実施。既存qwen2.5/qwen3を代用しない |

施工MD/READMEはGitHubの固定commitから取得済み。Python依存は配布lockに従いPyPIから導入済み。ROS/C++の不足依存はPC側で整備する。対象PCのbuild/install/venvはこのPC上で生成するため、他PCの生成済みフォルダをOneDriveで探して丸ごと搬入する手順ではない。

## 5. 配布担当・班・利用者への不明点

| ID | 確認すること | 確認先・必要な回答 | 影響・再開条件 |
|---|---|---|---|
| Q-01 | Ubuntu24.04・conda Humbleという現構成への適用方針 | Roy/配布担当。標準構成を独立に用意する前提か、現構成で使用する依存・配置差分は何か | 第三部以降の構築。既存環境を保全した具体的な施工方法を決める。通常の独立作業まで一律に追加承認が必要とするものではない |
| Q-02 | RMWの原本間差 | 大学PC指示はrmw_fastrtps_cpp、受領R7公式入口のROS側はrmw_cyclonedds_cpp。Roy/原本管理者に適用条件・採用差分を確認 | 正式GO2_VERIFY。確認対象はROS側RMW指定で、SDK内部DDSとは分けて扱う。原本を勝手に書換えない |
| Q-03 | 第四〜五部のWindows基準をnative Linuxで再現する際の条件 | Roy/配布担当。runtime・bridge・mailbox・パスに適用できる承認済み差分と版/ハッシュ | 公式入口の可搬化。Linuxビルド方法の調査だけでWindows基準との同等再現をPASSにしない |
| Q-04 | 第五部が依存する第四部資産の対応版 | 第五部文書は第四部01079e0a…、大学PC指示はe3ee5add…。配布担当に台帳上の対応関係を確認 | 第四/五部の配置・参照。固定原本を保全して照合し、最新版への自動置換をしない |
| Q-05 | 第四〜六部の配布済み/準備中の別、実際のアーカイブ名・格納先 | Roy/配布担当。A-01〜A-04の所在と対応版、利用者が取得後のローカル保存先 | 資産受領。OneDriveの存在・格納先を未確認のまま断定しない |
| Q-06 | 共通契約の班承認と実担当ノード統合の状態 | 班/契約管理担当。承認されたSchema版・証拠、担当ノード版・統合結果の有無 | ENV-09。未成立なら原本通りBLOCKEDを維持。今回の範囲を超えて担当統合や第七部施工を始めない |
| Q-07 | 報告書のOneDrive提出用作業フォルダ | 利用者。報告MDを置く指定フォルダのローカルパス | 報告コピーのみ。構築は妨げない。未指定ならローカルパスで終了報告。生ログ等は自動共有しない |

## 6. 資産・依存が揃ってから測定する事項

| 対象 | 未検証の内容 | 次の確認 |
|---|---|---|
| 第三部公式通信 | SDK LowState / ROS LowState / ROS SportModeState各3件以上 | 標準依存とRMW条件成立後、正式GO2_VERIFYを隔離下で実施 |
| 第三部通常Simulator | 対話Viewer、Controller active、12関節・odometer/IMU、固定立位6秒・最後3秒各0.005m以下、停止・再起動 | C++ Simulator/Guide完成後、通常起動と停止を順に検収 |
| 第三部距離技能 | 独立2試行、最終X0.50〜0.53m、横0.10m以下、前進8秒以内、終端速度0.01m/s以下、実立位・鮮度・回収 | 通常起動を停止・回収した後にSIM_VERIFY。閾値緩和なし |
| 固定LLM | context4096・threads5・GPU layers99等での搭載、応答時間、thinking無効、bridge/mailbox動作、全工程容量 | runtime/モデル受領後に実測。現PCのRAM/GPU値だけで成立・不成立や増設必須を断定しない |
| 第四部 | 独立3試行＋拒否試行、World State、Action、実測停止、Feedback、TASK_COMPLETE | 原本通り閉ループを検収。基準機のPARTIAL/L07-G04 FAILを維持 |
| 第五部 | 4場面、検出送受信、更新・0.6秒失効、実LLM出力 | 静止SCAN_01のみ。前進提案を実行しない |
| 第六部 | 非運動P01、静止P02、鮮度、時計後退、LowState/LowCmd、回収 | P01→P02。正式運動P04の別途Roy承認はP04に適用し、P01/P02の実施条件と区別 |

## 7. 必要なときだけ別途承認する操作

元の指示書が個別承認を求めるのは、管理者権限・大学の管理設定変更、第六部の正式運動P04、時刻同期停止等である。第四部の異なるruntimeによる同等再現には承認済み差分が必要。現在の調査・証拠整理・既存環境を保全した独立作業を再承認待ちに戻してはいない。

管理操作が必要になった場合は、M/Q項目に対応づけて、実行コマンド、対象・影響、変更前状態、復元方法を具体化する。本書はsudo、OS/ROSの入替え、サービス停止、時刻設定変更の実行依頼ではない。実機・第七部統合・外部推論API・GitHub pushは今回の対象外。

## 8. 再開の優先順と配布担当への確認文

1. M-01/Q-01とQ-02を確認し、第三部のunderlay・compiler・依存供給を確定する。
2. M-02〜M-05を解消できる構成で、ROS Message→C++ Simulator→Guideを構築し、原本の通信・通常立位・独立2試行へ進む。
3. A-01〜A-06とQ-03〜Q-05を配布担当へ確認する。第三部とは独立して、受領できる資産の照合・依存調査を進める。
4. 第四〜六部を各原本の依存・範囲内で施工する。未成立項目だけをBLOCKEDとし、閾値や基準機判定を変更しない。
5. Q-06が未成立ならENV-09をBLOCKEDで報告し、Q-07が指定された場合のみ報告MDをコピーする。

配布担当への確認文例（送信はしていない）:

> 第三部Rev1.1 ZIPは受領・SHA照合済みです。大学PCはUbuntu24.04・conda Humbleで、原本はUbuntu22.04・APT Humbleを前提としていました。対応する依存・配置差分と、R7のROS側RMW指定の適用条件をご確認ください。
>
> また、第四部L02/L06/L07、第五部SCAN_01、第六部A02/A03_R06の承認済み実装一式、配布台帳、アーカイブ/展開後SHA表、対象PC差分の配布先・採用版を教えてください。推論runtimeとGGUFの同梱/別取得、および第五部が参照する第四部の対応版も確認したいです。未配布のものは準備状況を教えてください。

回答が届いた際はIDごとに、回答元・日時、受領ファイル/版/期待SHA、実測結果、残件を追記する。認証情報・APIキー・共有URL・`.env` の内容を記録する必要はない。
