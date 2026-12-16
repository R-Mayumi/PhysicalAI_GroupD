# L09 固定立位検収

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

配布SIM_START/STOPを使用。FIXEDSTAND6秒、最後3秒のZ変動0.000302m、水平変位0.000967mで各0.005m以下。実高さ0.386760m、roll/pitch有限で立位。

evidence/l09_viewer_normal/。原本monitor6001 sample、trace最大gap約1.87ms。Rendererの表示とresize/正常停止も実測。後続のL11では元サイズ復元後のロボット立位画面を保存。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
