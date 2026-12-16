# Project 04：Unitree Go2 — L16 第四部 観測Simulator

Rev0.1｜2026-12-13｜大学PC Codex用

## 目的・前提
第四部専用観測器をNativeで新規構築する。

前提：L13・L14。独立作業は先行可。

## 施工手順
1. 第四部ZIPのREADMEに従いobserve/CMakeLists.txt、observe/mujoco、l06/stage/tools/sim_session.shを確認。MuJoCo C++3.3.6、unitree_sdk2_DIR、Boost、iceoryx include、RPATHを既設第三部に接続。独立buildでconfigure/build/link、lddを確認。
2. Scene/meshの原本SHAを保全し、第四部固有観測をロード。第五部7方向測距で代用しない。第三部通常Simulatorとの並行起動は禁止。
3. 隔離内で固定scene、有限状態、必要な状態feedbackと固定技能参照を実測。ここでは正入力/技能dispatch 0。観測器起動だけで閉ループ成立にしない。

## 検収・次工程
観測器build/link、固定scene、原本観測経路、非運動、回収が成立。

## 共通施工規則（全Loop適用）
- 総論・一括指示・同梱設計入力・各実行ZIPのREADME、固定GitHub施工原本を読んで実行する。調査だけで終了しない。既存第三部と受領原本を読取り保全し、独立Native作業コピー、試行別の新規出力を使用する。
- 調査→原因仮説→最小施工→実測→判定→原因修正→再検証を実行する。同一原因の修正候補は原則3回まで（提案上限）。同じ操作の反復は禁止。失敗ログを保持し、別の根拠ある経路へ切替可能。正式試行は合格まで反復しない。PASS後は追加指示なしで依存成立済みの次工程へ進む。外部阻塞があっても独立工程を続行する。
- 独立prefix内の依存取得・構築・互換patch・実行を許可する。管理者操作、大学設定・既存サービス・時刻同期変更、他者プロセス停止、実機接続/探索/指令、外部推論API、D/Fアクセス、GitHub pushは禁止。取得時のネットワークと仮想試験を分離する。運動試験は専用user/PID/network namespace、loのみ、IPv4/IPv6外部経路なし、Domain 1、LOCALHOST_ONLY=1、所有プロセス・ソケットのみ回収。隔離不成立なら運動禁止。推論はホストloopbackとファイルmailboxのみで接続。
- 固定モデル・Scene・技能・Schema・制御則・gain・物理閾値・失敗判定を変更して合格にしない。互換差分、原本SHA、現地生成物SHAを分離。旧PASSファイルを現地証拠に流用しない。実測不合格はFAIL、前提不足はBLOCKED、未測定は未検証。基準機の判定と現地判定を区別する。
- 作業rootをL13で確定し、LOOP_STATUS.md、reports/Lxx_REPORT.md、evidence/Lxx/<試行ID>/にコマンド・版・終了コード・原始ログ・計測・patch・回収を記録。終了時にmanifest、所有PID/UDP/TCP残留、原本保全を照合。外部阻塞は必要な資産/権限/操作・影響・再開条件を具体化する。
