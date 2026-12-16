# L11 Viewer・通常運用・再起動

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

通常起動・立位画面の表示、自分のMuJoCo windowだけのresize/元サイズ復元、正常停止、独立再起動後ENV-04/固定立位の再成立を確認。OSの表示アクセス制御を変更していない。

evidence/l11_viewer_restart/。viewer_fixedstand.pngは実際のViewer window。正常停止/再起動の機能判定PASS。全体の正式収束にはL10の距離基準確認が残る。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
