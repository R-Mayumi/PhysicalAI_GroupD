# Project 04：Unitree Go2 — L14 Native共通実行基盤

Rev0.1｜2026-12-13｜大学PC Codex用

## 目的・前提
既設Conda HumbleのABIと仮想隔離を再利用する。

前提：L13（該当資産）。独立作業は先行可。

## 施工手順
1. 既設Conda prefix・ROS overlayを明示sourceし、rclpy/ROS型・SDK・Python・NumPy・共有libの実ロードを記録。system/Condaの混在をldd等で点検。既存環境をdowngradeしない。
2. 専用user/PID/net namespaceでlo、routeなし、Domain1、LOCALHOST_ONLY、rmw_fastrtps_cppを実測。第四/六部は明示Fast DDS XML解除の採用設定、第五部は第三部profile XMLを実パス確認。R7公式Cycloneとは用途別に分離。
3. 原本契約19項目と試験用5 Topicの正常/不正各1件、UTF-8原文・型・QoS RELIABLE/VOLATILE/KEEP_LAST10・意味検査を確認。必要な独立依存を補い再試験。
4. 描画・所有PID回収・外部経路なしを確認。ホスト推論workerとの共有ディレクトリのみを境界とする。

## 検収・次工程
契約19/19、5 Topic 10/10、実ロード・隔離・回収成立。ENV-09は別判定。

## 共通施工規則（全Loop適用）
- 総論・一括指示・同梱設計入力・各実行ZIPのREADME、固定GitHub施工原本を読んで実行する。調査だけで終了しない。既存第三部と受領原本を読取り保全し、独立Native作業コピー、試行別の新規出力を使用する。
- 調査→原因仮説→最小施工→実測→判定→原因修正→再検証を実行する。同一原因の修正候補は原則3回まで（提案上限）。同じ操作の反復は禁止。失敗ログを保持し、別の根拠ある経路へ切替可能。正式試行は合格まで反復しない。PASS後は追加指示なしで依存成立済みの次工程へ進む。外部阻塞があっても独立工程を続行する。
- 独立prefix内の依存取得・構築・互換patch・実行を許可する。管理者操作、大学設定・既存サービス・時刻同期変更、他者プロセス停止、実機接続/探索/指令、外部推論API、D/Fアクセス、GitHub pushは禁止。取得時のネットワークと仮想試験を分離する。運動試験は専用user/PID/network namespace、loのみ、IPv4/IPv6外部経路なし、Domain 1、LOCALHOST_ONLY=1、所有プロセス・ソケットのみ回収。隔離不成立なら運動禁止。推論はホストloopbackとファイルmailboxのみで接続。
- 固定モデル・Scene・技能・Schema・制御則・gain・物理閾値・失敗判定を変更して合格にしない。互換差分、原本SHA、現地生成物SHAを分離。旧PASSファイルを現地証拠に流用しない。実測不合格はFAIL、前提不足はBLOCKED、未測定は未検証。基準機の判定と現地判定を区別する。
- 作業rootをL13で確定し、LOOP_STATUS.md、reports/Lxx_REPORT.md、evidence/Lxx/<試行ID>/にコマンド・版・終了コード・原始ログ・計測・patch・回収を記録。終了時にmanifest、所有PID/UDP/TCP残留、原本保全を照合。外部阻塞は必要な資産/権限/操作・影響・再開条件を具体化する。
