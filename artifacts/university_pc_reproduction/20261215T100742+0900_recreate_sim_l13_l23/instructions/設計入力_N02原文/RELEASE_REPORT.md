# 大学PC移植用実行資産 配布準備報告

2026-12-13、RY-N02。引渡し先は C:\Users\SPIC\Documents\DF-RT\UNIVERSITY_RELEASE_20261213\ 。各ZIPの規模・SHAはPACKAGE_LIST.mdとZIP_SHA256.txtを参照。

| 工程 | 判定 | 根拠 |
|---|---|---|
| P01 正式資産の特定 | PASS | 公開コミット3件のGit treeと各2文書のblobを照合。L07のL06凍結、SCAN_01 P01 MANIFESTと採用ラッパー、A03_R06凍結によって実行入口と呼出先を特定。N02元資産413ファイルを施工後再照合。 |
| P02 依存・移植箇所 | PASS | 固定依存、Windows/WSL・Conda ABI・DDS・時刻・鮮度を台帳化。大学PCの固定Git報告963777b5369a547a5655d727f671dd1d19583d01を読取照合。 |
| P03 LLM資産 | PASS | GGUFの容量・SHA-256と公式配布元の固定rev・LFS metadata一致。Windows llama-server実行ファイルのversion、hash、採用APIと引数を確認。 |
| P04 パッケージ作成 | PASS | 採用コード、Scene、設定、入口、外部資産台帳、N02成績を収録。両ZIPのUnitree mesh16点ずつを固定Git blobと照合し、適用通知を保持。 |
| P05 独立展開 | PASS（配布検証範囲） | 3ZIPのCRC、154エントリの展開安全性、151収録ファイルのSHA-256、採用ソースのバイト一致、入口・構文・秘密情報の形式・不要生成物を照合。 |
| P06 Windows引渡し | PASS | ZIP3件と文書を新規のWindows引渡し先へ配置。ZIP_SHA256.txtとDOCUMENT_SHA256.txtによるコピー後照合。 |

## 独立展開での検証

- 第四部は観測C++ Simulatorのビルド・リンク、固定Scene読込み、Planner拒否6件・binding3件を確認した。ビルドはN02既設SDK2とMuJoCo 3.3.6を明示使用し、未解決動的リンクは0。
- 第五部は展開した採用コードで静止4場面を実行。A全方向非交差、B中央反射、C中央非交差・側方反射、D欠測注入、EGL画像4枚を確認した。初回の検証スクリプトのセンサー総数条件は、L01の既存ray1本とSCAN_01専用7本を区別する形に訂正して再照合した。採用ソースは変更していない。
- 第六部はA02非運動向け判定と隔離ROS fixture試験を実行。独立Subscriberは原本適合18件、SUCCEEDED 0件、終了0、残留UDP 0。第三部原本契約は19/19 PASS。
- 生ログおよび試験画像は /home/spic/UNIVERSITY_RELEASE_WORK_20261213/tests/ に保全。ZIPにモデル、バイナリ、PCAP、仮想環境、ビルド成果物を同梱していない。

## 移植時の判定

第四部PARTIAL／L07-G04 FAIL、第五部静止参照実装、第六部PARTIAL_VALIDATED／A03総合FAIL、ENV-09 BLOCKEDを維持する。大学PCでのL13〜L23、Native llama-server／mailbox接続および全工程再現は未検証。現地CondaとDDS、時刻・状態鮮度、回廊と停止を独立に確認する。N02でのsystemd-timesyncdの一時停止は過去の第六部測定条件。Nativeの通常手順に含めない。L10の距離は始点からの世界X方向変位ΔXを使用し、当時の公開表は保全する。
