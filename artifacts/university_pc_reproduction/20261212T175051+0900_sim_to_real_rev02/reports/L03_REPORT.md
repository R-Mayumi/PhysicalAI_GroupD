# L03 ROS2基礎環境

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

Conda Humble/rclpy3.3.7、rclcpp16.0.3、Fast DDS2.6.4をunderlayとして使用。別user/PID/network namespace、loのみ、外部default routeなし、Domain1/localhost1で独立Pub/Subを実測。

evidence/l03_retry01/。5 Topic/10件のUTF-8原文一致、正常受理・不正拒否。設定QoSはRELIABLE/VOLATILE/KEEP_LAST10。Fast DDS discoveryのhistoryはUNKNOWN/depth0で返るため、history/depthのremote introspection成功とは扱わない。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
