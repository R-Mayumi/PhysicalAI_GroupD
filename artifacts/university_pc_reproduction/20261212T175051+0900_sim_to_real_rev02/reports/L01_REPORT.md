# L01 現状確認・移植方針

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

旧Bを保全し、新規ext4作業先に2 ZIPをCRC/パス検査後展開。第三部ZIPの既知SHA、release72件、固定資産33件、固定5 checkoutを照合。native Ubuntu24.04＋読取り専用Conda Humble＋独立prefixを採用。Docker/Podman実行体・socketはなし。独立22.04 rootfsはnative解決不能時の代替であり、今回は不要だった。

evidence/l01_route.json、session.json、evidence/final_target_environment.json。隔離/EGL診断成功。初回tarのroot wrapper想定ミスはarchive一覧から修正し、初回ログも保持。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
