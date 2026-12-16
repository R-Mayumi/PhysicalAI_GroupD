# L06 MuJoCo C++ Simulator

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

固定1eb6642…とMuJoCo C++3.3.6を使用。jstestのcstdint追加、古いConda DDS header/libraryがSDK同梱DDSをshadowしない検索順でビルド成功。scene/mesh、物理パラメータは変更していない。

evidence/l06_cpp_simulator/。固定scene起動、SDK LowState52件/Sport48件、12関節/IMU有限。原本の常駐bridge threadに合わせ配布停止方式SIGTERMで終了（binary rc=-15、検証wrapper rc0）。受動状態のため立位PASSの代用にはしない。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
