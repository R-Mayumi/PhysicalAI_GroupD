# Unitree Go2 第五部｜SCAN_01

SCAN_01は、仮想距離センサーからROS 2の検出、World State、ローカルLLMへの観測入力をつなぐ固定参照実装です。静止した仮想Go2の7方向測距を対象とし、運動の実行経路は接続していません。

## 利用開始

1. [第三部の固定公開版](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/08fc7d725a66be8d106b6e7fa6c017e6e2f46817)に従い、Windows上のWSL2 Ubuntu 22.04、ROS 2 Humble、描画環境を確認します。
2. [第四部の固定公開版](https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/01079e0a59bcef11dc08fd3b0748708a9a964df3)を参照し、固定Qwen3.5-4B Q4_K_M、Windowsのローカル推論とL06 Planner Interfaceの準備を確認します。
3. 大学OneDriveのD班限定案内から、承認済みの第五部実行資産、配布台帳、SHA-256表を取得します。[個人PC環境再現 Codex施工手順](<Project 04：Unitree Go2_第五部：個人PC環境再現_Codex施工手順.md>)と承認済み配布物の保存場所をCodexへ渡してください。資産が未提供の場合は事前診断まで進めます。
4. 準備後、Windowsの P01_START.ps1 で起動し、WSLの SCAN_01.sh stop または verify を使います。具体的な書式は施工手順にあります。

P01はMuJoCo **Python 3.17.0** の駐機シーンを使用しました。第四部の走行原型機は **MuJoCo C++ 3.3.6** を使用します。検出の実送受信は5/5件、World Stateの観測更新と失効は各4件。LLMは全場面で前進を提案しました。継続動作時の統合、実機LiDAR・YOLO、障害物回避・安全停止は未検証です。

共通契約はD班承認前の提案版です。DetectionResultはHITの表面点を運び、観測完了・被覆範囲・NO_HIT・UNKNOWNは参照実装の内部メタデータで保持します。将来のObservation Envelopeは改訂候補です。
