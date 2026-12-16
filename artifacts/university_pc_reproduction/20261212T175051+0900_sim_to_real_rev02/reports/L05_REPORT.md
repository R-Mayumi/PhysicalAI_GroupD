# L05 SDK2構築・局所通信

更新: 2026-12-13 05:41 JST

判定: **PASS**

入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。

固定SDK2 C++ b7fec60…をconfigure/build/install。これは同梱libの配置でありSDK全ソース再compileではない。最小C++実リンク、Domain1/loの局所DDS送受信、Python1.0.1送受信を確認。

evidence/l05_isolated/、evidence/l05_cpp_*、evidence/l05_python_transport.stdout.txt。SDK側DDSとROS側DDSは別プロセス/必要RMWで扱った。

実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。
