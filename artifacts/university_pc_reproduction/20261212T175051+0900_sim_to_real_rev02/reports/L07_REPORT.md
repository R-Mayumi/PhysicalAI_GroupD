# L07 Guide Controller構築・Active化

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

ros2_control/Controller Manager2.54.4等15 packageと固定Guide2fb5ca6…の6 packageを独立構築。古いament版headerのALL依存、GCC13に必要なstdexcept、libcap検索パスを環境/ビルド互換差分として解消。制御則・gainは変更していない。

evidence/l07_active_retry01/。joint_state_broadcaster/Guide active、12関節/odometer/IMU有限。最初のcleanup検査はdaemonの非同期終了前に走ったためFAILを保持し、最大5秒のgraceful drainで再検証。実測0.115秒で残留0。SCHED_FIFOは権限不足の警告があり、管理設定を変更せず通常policyで検証した。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
