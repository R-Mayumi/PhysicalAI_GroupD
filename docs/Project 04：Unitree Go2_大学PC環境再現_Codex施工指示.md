# Project 04：Unitree Go2 — 大学PC環境再現 Codex施工指示

Rev0.1｜2026-12-09｜対象：D班 大学PC｜施工責任：対象PCのCodex

## 0. 今回の依頼（実行指示）

本書を受領したCodexは、資料確認だけで終了せず、大学PC上で第三部の標準環境を再現し、第四〜六部の実行資産の配置・依存確認・可能な範囲の仮想検収を実施せよ。以下の範囲内で読み取り診断、承認済み資産の取得、独立作業先への展開・ビルド・試験・報告を進める。前提不足の工程だけをBLOCKEDとし、独立して可能な作業は続ける。管理者権限や大学の管理設定変更、追加配布資産が必要な場合のみ、具体的な理由と操作を提示する。

目的は大学PCでRoyYoの既存成果を再現すること。第七部の統合開発や実機運動は今回の対象外。大学PCのOS・構成は未確認であり、Windows/WSLを既成事実としない。既存Linux環境があれば先に調査し、標準との差異を記録する。既存環境を壊してまで基準機に合わせない。

## 1. 正式な施工原本（GitHubから読み取り取得）

Repository: https://github.com/R-Mayumi/PhysicalAI_GroupD

| 部分 | 固定Commit | 読むべき施工原本 |
|---|---|---|
| 第三部 | `08fc7d725a66be8d106b6e7fa6c017e6e2f46817` | `Project 04：Unitree Go2_個人PC環境再現_Codex施工手順.md`、README.md、PC_ACCEPTANCE_REPORT_TEMPLATE.md |
| 第四部 | `e3ee5add13919c59b279c34d204c16305e9197d6` | `Project 04：Unitree Go2_第四部：個人PC環境再現_Codex施工手順.md`、README.md |
| 第五部 | `81dfe3d4e80b1deeb227e0818f675a526822f86a` | `Project 04：Unitree Go2_第五部：個人PC環境再現_Codex施工手順.md`、README.md |
| 第六部 | `a2414dad055b08dec8c53b0b339f858548ca2c01` | `Project 04：Unitree Go2_第六部：個人PC環境再現_Codex施工手順.md`、README.md |

既存checkoutを変更せず、新規の参照専用ディレクトリで固定Commitを取得・照合する。各原本を全文読んでから施工する。本書は全体の順序と大学PCへの適用範囲を指定するもので、各原本の詳細な検収条件を置換しない。第四〜六部のGitHub公開文書だけでは実行資産は揃わない。

## 2. U01 — 大学PCの現状確認（直ちに開始）

- OS、CPU/architecture、RAM、GPU/VRAM、driver、Vulkan、空き容量、Python、Git、CMake、ROS 2、DDS、MuJoCo、Ollama/llama-server、既存モデル、既存Workspace、実行中プロセスを読み取り確認する。WindowsならWSLの版・ディストリビューション・WSLgも確認する。Linuxなら既存ROS Humbleと表示環境を優先調査する。
- OneDriveの利用者が指定したD班共有フォルダ又は本書の置かれたフォルダから配布台帳、ZIP、SHA-256表を確認する。全ドライブの探索は禁止。D/Fドライブへアクセスしない。認証・共有URL・APIキーをログへ記載しない。
- Go2への接続・DDS実機探索・動作指令は禁止。試験ネットワークは専用PID・user・network namespace、loのみ、外向きdefault routeなし、ROS_DOMAIN_ID=1、ROS_LOCALHOST_ONLY=1、rmw_fastrtps_cpp。隔離と描画を事前に確認する。
- 基準：Ubuntu 22.04 x86_64、Python 3.10、ROS 2 Humble。RAM16GB・空き30GBは第三部の推奨目安であり全工程の容量保証ではない。大学PCのGPUと実際の必要容量を調べる。
- 既存の大学・他メンバーの資産、環境、プロセスを保全。新規証拠ディレクトリにPC情報・版・取得元・コマンド・終了コードを保存。既存の同名Workspaceがあれば上書きせず別作業先を設定し、参照パスを記録する。

## 3. U02 — 承認済み配布物の照合

第三部の `DTEAM_GO2_STANDARD_Rev1.1.zip` と班の信頼できる別途SHA-256、第四〜六部の承認済み実行資産・配布台帳・ハッシュ・対象PC差分を確認する。第四〜六部のZIP名称は実際の配布台帳を正とし、推測で作らない。

ZIPのSHA-256、unzip -t、展開パス・リンク安全性、展開後のmanifestを照合。第三部は `RELEASE_MANIFEST.sha256` と `sources/FIXED_ASSETS.sha256` を検査。自分で計算したハッシュを承認済み期待値の代用にしない。欠品や不一致は具体的なファイル名・必要版・取得先を報告し、該当工程のみBLOCKED。既存の正規資産は再利用し、最新版で代替しない。

OneDriveは搬送経路とし、実行Workspace・build・venv・証拠はローカルLinuxファイルシステム（Windows側ランタイムはローカルWindows作業先）に置く。既存build/install/venvの丸ごと移植はしない。

## 4. U03 — 第三部標準環境再現（最優先）

原本P01〜P07と配布物内READMEを順に実行。標準配置 `$HOME/DTEAM_GO2_STANDARD`。固定SDK2 C++、ROS Message overlay、Guide Controller、MuJoCo C++ 3.3.6、専用venvを対象PC上で構築する。Guide Controller固定commit `2fb5ca67b2b5e7325baca03cb55553c11218dcf8` を台帳と照合する。

- `PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`：SDK LowState、ROS LowState、ROS SportModeState各3件以上、隔離・回収。
- `SIM_START.sh` / `SIM_STOP.sh`：Controller active、12関節、有限odometer/IMU、FIXEDSTAND、6秒観測・最後3秒の水平/Z変動各0.005m以下。
- 停止回収後 `SIM_VERIFY.sh`：独立2試行。世界X最終変位0.50〜0.53m、最大横偏差0.10m以下、前進8秒以内、終端1秒最大水平速度0.01m/s以下、実立位・鮮度・回収を原本通り確認。SIM_VERIFYは自動運動を含むため他試行と重ねない。
- 共通Schema原本と意味検査、オフライン19項目、5 Topicの試験ノード間送受信を原本通り確認。`std_msgs/msg/String`、RELIABLE / VOLATILE / KEEP_LAST 10。共通契約の班承認と担当ノード統合が未成立ならENV-09はBLOCKED。
- `tools/r1_drive.py` の基準SHA-256 `6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1`、`contracts/Go2_共通インターフェース.schema.json` の基準SHA-256 `cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe` を配布台帳と照合。差異があれば勝手に修正しない。

## 5. U04 — 第四部認知環境

第三部の依存が成立し、承認済み実行資産が存在する場合のみ `$HOME/DTEAM_GO2_COGNITIVE` に構築。L02/L06/L07、観測Simulator、固定モデル・bridge・scene、ローカル推論を原本通り再現。観測Simulatorは対象PCでビルド。

基準：Windows llama-server Vulkan 2.86.0 (59b7165)、Qwen3.5-4B Q4_K_M、GGUF SHA-256 `25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c`。context4096、threads5、GPU layers99、parallel1、temperature0、seed42、max生成140、HTTP timeout80秒、thinking無効。127.0.0.1:19677・試行別mailbox。Linux native等で異なるruntimeを使う必要があれば、互換性調査まで進め、承認済み差分なしに同等再現と判定しない。

Windows基準入口 `PROTOTYPE_START.ps1` / `PROTOTYPE_VERIFY.ps1` / `PROTOTYPE_STOP.ps1 -Session <session>`。原本P05の独立3試行＋拒否試行を実施可能な場合に限り実行し、実LLM、World State、Action、実測停止、Feedback、TASK_COMPLETEを区別。閉ループ3回中2回以上。L07-G04 FAIL・第四部PARTIALの基準機判定は変更しない。

## 6. U05 — 第五部検知環境

承認済み資産があれば `$HOME/DTEAM_GO2_PERCEPTION` へ配置。MuJoCo Python 3.17.0（C++ 3.3.6と混同しない）、jsonschema4.23.0、Humble system NumPy1.21.5、第四部L06/L07を参照。Windows基準入口 `P01_SCAN_01/P01_START.ps1 -Session <session>`、WSL `SCAN_01.sh stop <session>` / `verify <session>`。SCAN_01は静止7方向測距であり、Guide Controllerや走行入口を起動しない。

4場面（NO_HIT、正面HIT、側方HIT、欠測UNKNOWN）、DetectionResult送受信、World State更新・0.6秒失効、実LLM出力を記録。前進提案を実行しない。ray非交差は回廊全体の安全保証ではない。

## 7. U06 — 第六部Action環境

承認済み資産があれば `$HOME/DTEAM_GO2_ACTION` に配置。A02固定Adapter、A03_R06採用Supervisor/Client/監視/評価を原本と照合。基準機はACT_01 PARTIAL_VALIDATED、A03総合FAIL（T01 PASS/T02 FAIL/T03 BLOCKED）。

原本P03の非運動P01→静止P02を優先。P01はSimulator/技能を起動せず、ROS要求結果・ID・原文一致・異常系を検査。P02は隔離下で5秒以上安定待機、水平/Z変動各0.005m以下、正入力/技能dispatch 0、鮮度0.6秒以内、LowState/LowCmd、時計後退、回収を確認。

今回は環境再現を主目的とし、第六部の正式運動P04は別途Royの承認を得て実施する。入口は配布台帳で照合した `run_acceptance.sh`、`run_trial.sh`、`supervisor.sh`、`lifecycle.sh`、`verify_formal.py`。既存証拠出力先の再利用禁止。先行不成立時に後続試行を停止。時刻同期は現況の読取りだけを行い、systemd-timesyncd停止やWindows時刻設定変更は別途承認なしに行わない。

## 8. U07 — 第七部準備のための参照資産（読取りのみ）

以下を独立参照として取得可能なら固定Commitで保存し、README・依存・入口だけを一覧化する。merge、共通契約変更、モデルAPI呼出し、実機実行はしない。担当割当や採用を確定しない。

| 成果 | Branch | 2026-12-09確認Commit |
|---|---|---|
| 町田 VLM | `perceptin_machida` | `3722bc092f28de76cc4dfd0d5dd8c04e8230cb46` |
| 吉田 自然言語/技能 v0.5.0 | `feature/yoshida-language-actions-v0.3.0` | `dc0dc33998735b4cbe1c4091f0a0d1254633d09b` |
| まゆみ UWB | `feature/go2-owner-call` | `aa851f6909381f0df96bb12f6629a70efa88577b` |
| LiDAR既存参照 | `ObjectAvoidanceByLiDAR` | `356e8b718d43df31d0e443e6f9e5f9cd1c00aeba` |

第七部の独立Physical Safety要求は維持する。本体側回避制御周期・応答時間・停止距離は外部状態鮮度と別評価。今回、原厂回避の有効性や実機安全性をPASSにしない。

## 9. 報告・終了条件

新規の `UNIVERSITY_PC_REPRODUCTION_REPORT.md` を作成し、以下を日本語で報告する。

1. PC実測構成、利用した既存環境、施工先、取得元と固定版・SHA-256。
2. U01〜U07のPASS/FAIL/BLOCKED/未検証、各項目の証拠位置。環境構築・実行成功・正式検収は別判定。
3. 第三部ENV-01〜09の対象PC実測、第四〜六部の試行結果。基準機の数値を大学PCの結果として転記しない。
4. 現在実行できる機能、実行できない機能、不足資産の具体名と必要取得先、次の最小作業。
5. 実際に存在する起動・停止入口、使用方法、ログ位置を簡潔なREADMEに整理。新規wrapperは必要性と承認なしに増やさない。
6. 所有プロセス・ソケット回収、隔離、既存資産保全、設定変更の有無。証拠manifestを作成。

報告MDは利用者指定のOneDrive作業フォルダへコピー可能な場合にコピーする。秘密・個人情報・生ログ・PCAPは勝手に共有しない。元の証拠はローカルに保存する。OneDriveが未確認ならローカル絶対パスを報告。

既存の大学設定変更、D/Fアクセス、GitHub push、他者branch変更、実機接続、無制限再試行、閾値緩和、外部推論API使用は禁止。実機統合や第七部施工に進まず、報告で終了する。
