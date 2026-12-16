# Project 04：Unitree Go2 第四部 個人PC環境再現 Codex施工手順

## 実行範囲

この文書を対象PCのCodexへ渡す。構築、試験、後片付け、結果報告を順に行う。対象は固定の0.5 m仮想タスク。既存Workspace、第三部の固定資産、契約原本、検収基準、公式設定を保全する。D/Fドライブ、実機、公開GitHubへの書き込み、外部推論APIを使用しない。モデルや依存物の新規取得には利用者が承認した配布元を使う。管理者権限が必要な操作は理由と正確なコマンドを提示し、承認済みの作業を先に進める。

## P01 事前診断

WindowsとWSL2の版、Ubuntu 22.04 x86_64、CPU、RAM、GPUとVulkan、ストレージ、WSLgの表示、Bash、Python 3.10系、Git、CMake、C++17、ROS 2 Humbleを確認する。WSLのクリーンシェルから unshare、ip、ss、timeout、xwininfo を確認する。既存overlayやvenvを混在させない。専用名前空間でloのみ、外向き既定ルートなし、X11表示への到達を確認する。Windowsの127.0.0.1:19677を利用できるか確認する。既存プロセスは所有者の許可なく止めない。

## P02 第三部受領と検収

[第三部の固定入口](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/08fc7d725a66be8d106b6e7fa6c017e6e2f46817)にある第三部用施工手順を先に使う。大学OneDriveのD班限定案内から DTEAM_GO2_STANDARD_Rev1.1.zip と承認済みSHA-256を取得する。Windowsでは Get-FileHash -Algorithm SHA256 -LiteralPath でZIPを照合し、展開後に sha256sum --strict -c RELEASE_MANIFEST.sha256 と固定資産を照合する。標準WorkspaceはLinuxホームに置く。第三部の構築・通信・Simulator検収を対象PCで記録する。ENV-09の契約承認と担当ノード統合は別判定として扱う。

## P03 第四部受領と配置

班から第四部の承認済みファイル一覧、アーカイブSHA-256、展開後のSHA-256表、配布版識別子、適用可能なPC差分を受領する。取得元と適用順序を記録し、展開前後に全件照合する。未提供、未承認、ハッシュ不一致、移植差分の不足はBLOCKEDとして扱う。この公開文書だけで第四部を構築できると判断しない。

新規の DTEAM_GO2_COGNITIVE をLinuxホームで確保する。第四部の認知層（l02の幾何・鮮度、l06のPlanner/Binding/実行・Viewer）、観測Simulatorのソース・観測差分とscene、l07のWindows/WSL起動・集計を配置する。第三部で対象PC上に生成したROS Message overlay、Guide Controller install_r9、SDK2 C++、MuJoCo 3.3.6、固定技能・結果評価・契約専用venvへ読み取り専用でつなぐ。Draft 2020-12対応のjsonschema 4.23.0を基準版として確認する。照合済みの第三部候補には tools/r1_drive.py、tools/sim_result.py、tools/sim_acceptance.py、契約原本、環境スクリプトが含まれる。overlay、SDK2ライブラリとController実行資産は対象PCで生成する。

観測Simulatorは対象PCでビルドする。承認済みソース一式の observe/CMakeLists.txt、src、config.yaml、MuJoCoへの参照、scene/meshの解決を確認する。固定元の構成は CMake Release、C++17、unitree_sdk2、MuJoCo 3.3.6、Boost program_options、GLFW、yaml-cpp、fmt。CMakeの例は下記。CMakeCache・build・install・venvの持ち越しを避ける。

~~~bash
standard="$HOME/DTEAM_GO2_STANDARD"
cognitive="$HOME/DTEAM_GO2_COGNITIVE"
observe="$cognitive/l06/stage/r9_mujoco_cpp/observe"
cmake -S "$observe" -B "$observe/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$standard/r9_sdk2"
cmake --build "$observe/build" --target unitree_mujoco --parallel 3
~~~

受領元を保存し、対象PC用の作業コピーだけでWSLユーザー／ディストリビューション、Windowsランタイム・モデル・ログの位置、参照リンク、生成したCMakeパスを調整する。Windowsの通常の実行ポリシーに従えるローカルディレクトリへ起動スクリプトを配置する。Windows側実行用bridgeとWSL側照合用bridgeは同一の承認済み作業コピーにそろえる。変更差分と前後のSHA-256を残す。ロジック、Prompt、Path以外の設定、DDS、隔離、運動基準を変更しない。対象PCでの承認済み可搬化と再検収が未済なら実行しない。

## P04 Windows推論と隔離

基準はWindows llama-server Vulkan 2.86.0（観測build 59b7165）、Qwen3.5-4B Q4_K_M。GGUFの取得候補は以下の固定ページ。取得品 SHA-256 は 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c と照合する。ランタイム本体と同梱バックエンド依存も配布版台帳で確認し、別版の代用を検証済みとしない。[固定GGUF配布元](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/blob/e52a809eba94f740f51bdd80a73f189d06ac9347/Qwen3.5-4B-Q4_K_M.gguf)

基準設定は context 4096、threads 5、GPU layers 99、並列1、temperature 0、seed 42、生成上限140、HTTP timeout 80秒、thinking無効。127.0.0.1に限定し、WindowsとWSLは試行ごとのファイルmailboxで連携する。WSLのSimulator、ROS 2、SDK DDSは専用PID・ネットワーク名前空間とDomain 1、lo。起動前後のプロファイル、インターフェース、パケット、所有プロセスを確認する。隔離を確認できない場合は起動を中止する。

## P05 固定タスクの再現と提出

通常試行はローカルPowerShellから .\PROTOTYPE_START.ps1、再現検収は .\PROTOTYPE_VERIFY.ps1 を使用する。両方を同時に起動しない。別端末から .\PROTOTYPE_STOP.ps1 -Session セッション名 で停止を要求する。STARTの表示または検証結果で対象セッションを確認する。起動・Action成功・タスク達成・正常終了・回収を別々に判定する。

VERIFYは独立初期化した3試行と別の拒否試行。実LLMの前進選択、最新World Stateの0.6秒鮮度確認、正式Action Request、物理運動、実測停止・立位、更新World State、同一タスクへのFeedback、実LLMのTASK_COMPLETEまで証拠化する。最終世界X 0.50〜0.53 m、最大横偏差0.10 m以下、前進8秒以内、最後1秒の最大水平速度0.01 m/s以下、物理立位を確認する。閉ループは全3試行中2回以上。試行の選別や基準変更を行わない。占有・Scene変更時はモデルのWAITとGate拒否を区別し、運動入力がないことを確認する。

対象PC識別、使用版・ハッシュ、隔離、全試行の実測、失敗原文、残件、証拠保存先を班指定様式に記録する。固定基準機の値は対象PCの実測値に転記しない。試行不足・観測欠損・未再現の項目は区別する。異常時の物理停止、連続技能、実機、未承認の担当ノード統合をPASSとしない。ログやPCAPはローカルで保全する。

## 接続候補

Perceptionは時刻・時計・座標系・単位・情報源・有効性・カバレッジを付けた検出と機体状態を用意する。MuJoCo幾何とセンサーのHIT／NO_HIT／UNKNOWNを区別し、World Stateの検証後にL05-Bの入力へ投影する。Actionは登録技能IDを受け、固定引数を持つ正式Action RequestへBindingし、独立Admissionを経て実測Action Resultを返す。現状は simulation の固定技能と WAIT／TASK_COMPLETEのみ。承認済み契約原本と担当ノードで別途検証し、役割やTopic/QoSの決定を先取りしない。

| 境界 | 現行原型で照合する値 | 将来接続で必要な検証 |
|---|---|---|
| Perception → World State | timestamp_ns、clock、frame_id、機体pose・velocity、物体、回廊、観測有効性。m、rad、m/sの表現を保持 | 時刻・座標変換、センサー校正、被覆範囲、欠測、担当ノード実測 |
| Planner → Binding | FORWARD_050、WAIT、TASK_COMPLETE。理由と期待効果は記録用 | 任意の自然言語制約や再入を扱うには独立検査が必要 |
| Binding → Action | simulation、odom、forward_distance。target.distance_m は0.5。duration_s と speed_mps は null。0.6秒はAdmissionの観測鮮度 | 承認済みSchema、登録技能、実行認可、通信隔離を個別検証 |
| Action → Feedback | 同一request_id、状態・理由、実測poseと距離、stop_confirmed。FSMと物理停止を照合 | 担当ノードとの統合、異常時の実停止観測。WAITには物理停止の保証がない |

### Rev0.3 設計境界及び第七部への引渡し（2026-12-08）

| 責務 | 設計上の役割・現状 |
|---|---|
| Task Authorization | 目標、許可技能、権限、有効期限、取消・終了等の独立検査。汎用タスク制約と完了再入の拒否はL07-G04 FAILを維持する。 |
| Physical Admission | 外部観測の鮮度・姿勢・回廊等に基づく開始・継続の許可または拒否。現行の仮想原型機のGateを指す。 |
| 本体側Physical Safety | 外部LLM・外部PCの応答を待たず、運動要求への優先介入、即時物理制御、局部回避・保護停止を担う設計要求。実機未検証。 |

既存仮想実験の0.6秒は外部観測鮮度の基準として維持する。本体の安全制御周期、危険検出から介入までの時間、介入から物理停止までの時間・距離とは別々に評価する。WAIT／TASK_COMPLETE、実行拒否、停止指令送信、実測停止、資源回収を区別し、停止未確認のまま自動再開しない。

第六部ACT_01はPARTIAL_VALIDATED、A03正式総合FAIL。T01で独立要求から実測結果の返却まで成立し、T02では回廊条件不成立による継続拒否とFAILED返却が成立した。ただし異常時物理停止と正常終了は未成立。第四部の実測・判定を遡及変更しない。

Go2 EDU純正回避の対応モード・ファームウェア・SDK経路・制御周期・応答時間・停止距離・通信断／外部AI無応答時の挙動、優先介入及び結果反映は第七部の調査・実証対象とする。純正機能の存在を安全保証としない。不足時は安全設計を再審査する。実機試験は利用権限、監督、独立停止手段、試験区域、観測・停止条件及び必要な共同承認が成立した後に別工程で行う。

本節は設計要求の補正であり、今回の個人PC再現手順、固定契約、実行資産、検収閾値の変更指示ではない。純正回避の追加実装や実機試験を本施工で行わない。
