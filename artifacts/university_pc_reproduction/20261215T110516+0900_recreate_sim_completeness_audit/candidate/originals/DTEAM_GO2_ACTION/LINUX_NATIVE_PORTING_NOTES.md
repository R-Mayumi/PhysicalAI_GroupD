# Linux Native移植メモ｜L13～L23の設計入力

採用資産を展開した領域を読取り基準とし、変更作業と試験出力を別領域にする。PUBLIC_REFERENCE.tsvは公開2文書のコミットとblob、SOURCE_PROVENANCE.tsvは実行採用元を示す。保全用の旧台帳・報告はN02当時の相対リンクと参照先を保持する。ZIPの現行入口と手順は各READMEを使用する。

| ファイル | Nativeで確認・変更する箇所 |
|---|---|
| 第四部 l07/PROTOTYPE_{START,STOP,VERIFY}.ps1、l07/L06_RUNTIME.ps1、l06/run_windows.ps1 | Windows Process／Job、wsl.exe、UNC、Windows llama-serverとモデル絶対パス。Nativeの起動所有権・停止・終了コードを新しい作業コピーで接続。 |
| 第四部 l07/prototype_wsl.sh、l07/session_result.py、l06/stage/tools/sim_session.sh | 実行ルート・ログ先、既存条件、C++観測ビルド、第三部へのoverlay・SDK2参照、PATHリセットのConda対応。PID／network namespace、受付と回収の順序を保つ。 |
| 第四部 observe/CMakeLists.txt と observe/mujoco | MuJoCo 3.3.6への相対接続、SDK2の unitree_sdk2_DIR、Boost、固定iceoryx include、RPATHを点検。C++観測器は第三部の通常Simulatorと並行運転しない。 |
| 第五部 P01_SCAN_01/P01_START.ps1、SCAN_01.sh、src/isolated.sh | WSL入口をNative監督とmailbox workerに接続。標準と第四部のroot、go2_sim／go2_contract interpreter、ROS/NumPyのABIを整理。src/simulator.pyは作業コピーのscan XMLを生成して上書きするため書込み先を確認。 |
| 第六部 A03_R04/implementation/p01.sh、tests/run_isolated.sh | P01の非運動ハーネス。出力ルート、Conda Python、QoS/API差分、FIXTUREであることを確認。P01は独立通信かつ技能起動0。 |
| 第六部 A03_R06/implementation/{run_acceptance.sh,run_trial.sh,supervisor.sh,verify_formal.py,freeze_and_accept.sh,check_integrity.sh} | /home/spic、Path.home()配下、固定出力先、旧凍結台帳内の絶対パス、状態PASSファイル。相対化／設定化はNative作業コピーに限定。P01/P02のステータスは現地の測定から作る。原本ハッシュとNative凍結マニフェストを分ける。 |
| 第六部 src/{adapter,executors,ros_node}.py、A03_R06/implementation/{lifecycle,record,observe_trial,geometry,wire_check} | 共通Schema、技能、タイムアウト、状態鮮度、回廊計算、終端観測の各責務。実行下の停止処理と物理停止を別判定。wait_probe.cppは必要時にNative再ビルド、wire解析はA03_R05/implementation/analyze.pyを参照。 |
| 第六部 service_workflow_passive.sh | N02時刻比較の保存用。root/runuser spic、systemd-timesyncd、WSL/Hyper-Vを前提とする。Nativeの通常起動へ移植しない。管理設定の変更は今回の施工境界外。 |

### 同一ホストの推論接続

Nativeはllama-serverをホストloopbackだけにbindし、隔離外側の所有workerから接続する。隔離側との境界は同じローカルディレクトリのファイルに限定する。元のPowerShellのAPI body・入力と出力名・timeout・原子的なanswer renameを再現。各IDの *.request を1回処理し、*.started、*.answer、props.json、ready、done を原本規約と照合する。起動・停止は所有PIDと対応ログで検収。PlannerやSimulatorの隔離を解除してホストHTTPポートへ直接接続する構成は採用しない。

### 受領側工程案

| ID | 作業と証拠 |
|---|---|
| L13 | 第三部Native既設構成、CPU/GPU/RAM、Conda prefix、申告版、ZIPおよびSchemaのハッシュ確定。 |
| L14 | オフラインで名前空間、lo、Fast DDS/Domain 1、ROS型、underlay/overlay、別ABI混入を検査。 |
| L15 | 固定GGUFとNative llama-serverをハッシュ固定。ローカルHTTP・strict JSON・reasoning設定、CPU/GPU/メモリ/遅延の実測。 |
| L16 | 第四部の観測Simulatorを新規build。Sceneと7方向ではなく第四部固有観測を原本と照合し、固定技能と出力観測経路を整理。 |
| L17 | 第四部のPlanner契約、mailbox、鮮度・回廊・no-dispatch条件を静的／非運動で確認。 |
| L18 | 第四部L07の起動・停止・仮想独立検収。G04とPARTIALの既知制約を保存。 |
| L19 | 第五部4場面の7方向観測、Schema、5件の独立ROS送受信、World Stateの失効と更新。 |
| L20 | 第五部→第四部Planner接続の非運動検収、TTL、欠測、応答・回収。 |
| L21 | 第六部のP01非運動、各QoS、wire一致、同一request_id、拒否経路。 |
| L22 | 第六部の静止P02、時刻とfreshness、回廊、終了順を検証。サービス変更なしのNative条件を測る。 |
| L23 | P01/P02成立後に、固定Sceneと独立隔離下のみで正式試行。判定・失敗・回収を保存。 |

測距やPlanner出力に物理実行権限はない。第四部から第六部までの実運動検収は仮想環境と固定条件に限る。距離は開始位置からの世界X方向変位 ΔX を使用する。既存基準は ΔX 0.50〜0.53 m、横偏差最大0.10 m、正入力8秒以内、終端1秒最大水平速度0.01 m/s以下、実立位、観測0.6秒以内。異常時の停止保証・連続技能・ENV-09統合は別検証。

第六部の旧 check_integrity.sh はA01〜A03の原始証拠を照合対象に含む。受領側は配布台帳とEXTERNAL_ASSETSで起点を確認し、現地構成のbase-line/fingerprints.pre、終了時対照、正式用凍結台帳を現地作業コピーで生成する。旧証拠ツリーを再現するためにPASS状態を流用しない。verify_formal.pyが要求する凍結・指紋・原始ログを先に点検し、欠落した項目は検収前に解消する。時刻調査に進む場合はrealtime/monotonicの記録、同じ窓のLowState/LowCmd、CPU、ROS状態鮮度を対応付ける。異常再発時は原始証拠を確保して停止する。
