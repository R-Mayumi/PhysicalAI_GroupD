# Project 04：Unitree Go2 第五部 個人PC環境再現 Codex施工手順

## 対象と境界

対象PCで承認済みのSCAN_01を取得し、仮想センサーからPlannerへの入力を確認して証拠を報告する。既存環境、固定資料、Schema、モデル、Promptを維持する。D/Fドライブ、実機通信、物理Action、外部推論API、GitHubへの書込みを使わない。第五部ではGuide Controllerや第四部の走行入口を起動しない。

## P01 事前診断と依存確認

Windows、WSL2 Ubuntu 22.04 x86_64、Python 3.10系、ROS 2 Humble、WSLgまたは利用可能なX11、Vulkanを確認する。WSL内で unshare、ip、ss、timeout を確認する。ユーザー・PID・ネットワーク名前空間を分け、loだけ、外向き既定ルートなし、描画可能であることを確かめる。対象PCで既存の推論やROSが動作中なら所有者の確認なしに停止しない。

第三部の標準環境から go2_sim の **MuJoCo Python 3.17.0**、go2_contract の jsonschema 4.23.0、Humble用システムNumPy 1.21.5、原本Schema、ROS・DDS設定と受動パケット確認を参照する。第四部から既存L06 Planner Interface、L07 Windows bridge、Qwen3.5-4B Q4_K_Mを参照する。第四部のMuJoCo **C++ 3.3.6** は別工程の走行用であり、SCAN_01の起動依存に含めない。 [第三部固定版](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/08fc7d725a66be8d106b6e7fa6c017e6e2f46817) · [第四部固定版](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/01079e0a59bcef11dc08fd3b0748708a9a964df3)

## P02 承認済み資産の配置と照合

班から第五部の承認済み配布物、SHA-256、対象PC差分を取得し、展開前後を照合する。第三部標準、第四部参照、第五部作業先をLinuxホームに分ける。P01固定元を保全し、DTEAM_GO2_PERCEPTIONの新規作業コピーに実行資産を配置する。MuJoCoのscene・モデル・mesh参照、Windowsのローカル実行入口、L07 bridgeの一致を確認する。WindowsまたはWSLに固有のパスがある場合は、対象PCで承認済みの配置差分を作業コピーに適用し、差分とハッシュを記録する。ロジック、モデル設定、Prompt、Schema、DDSは変更しない。

パッケージ、承認済みの配置差分、正規取得元、対応版が不足する場合はBLOCKEDを記録する。この文書とREADMEだけで実行資産がそろったと判断しない。第三部・第四部の既存ライブラリやモデルを重複取得しない。

## P03 起動・停止・再検収

承認済みのWindows作業ディレクトリからローカルPowerShellで起動する。固定入口では作業ディレクトリ直下にP01_SCAN_01とL07_PROTOTYPEを配置する。各実行は未使用の英小文字・数字・ハイフンのセッション名を使う。

~~~powershell
.\P01_SCAN_01\P01_START.ps1 -Session my-scan01
~~~

Windows推論は127.0.0.1:19677だけにbindし、WSLとの連携は試行ごとのファイルmailbox。ROS側は専用名前空間、lo、Domain 1、ROS_LOCALHOST_ONLY、rmw_fastrtps_cpp。別のWSL Bashから停止を要求する。正常終了後の再照合はverifyを使用する。verifyは当該runのverified/を生成する。

~~~bash
cd "$HOME/DTEAM_GO2_PERCEPTION"
./SCAN_01.sh stop my-scan01
./SCAN_01.sh verify my-scan01
~~~

STOPは実行中の停止が必要な場合に使う。正常検収では4場面が終わってからverifyを用いる。隔離が確認できない場合は起動しない。終了後はWSLの子プロセス・UDPとWindows推論口の回収を確認する。実行ログは evidence/P01/raw/runs/セッション名 に残る。

## P04 検収と報告

実測のA（7方向NO_HIT）、B（正面HIT）、C（中央NO_HIT・側方HIT）、D（注入欠測でUNKNOWN）を区別する。第三部のDetectionResultをJSONとして /groupd/detection へ送り、std_msgs/msg/String、RELIABLE／VOLATILE／KEEP_LAST 10、送受信の同一バイト列、World Stateの観測更新と0.6秒を超えた旧観測の失効を確認する。障害物の真値は独立評価だけに用いる。有限のrayの非交差を回廊全体の安全性へ拡張しない。

実LLMに観測変化が伝わったことと出力内容を保存する。前進の提案は実行せず、安全性の判定とは別に評価する。端末構成、使用版・ハッシュ、観測値、送受信件数、更新・失効件数、推論結果、隔離・回収、残件を対象PCの実測として報告する。他PC結果の転記、無制限の再試行、継続動作・実機・担当ノード統合のPASS扱いを行わない。
