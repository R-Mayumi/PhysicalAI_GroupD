# Project 04 — Unitree公式通信インターフェース検証（R7-H）

## 目的・唯一入口

`bash simulation/GO2_VERIFY.sh` をD班リポジトリのルートから実行する。

Unitree公式MuJoCo（Go2）をローカル起動し、同じ仮想機体の `LowState` を SDK2 Python とROS 2でそれぞれ3件、`SportModeState`をROS 2で3件受信する。**低レベル制御指令を送信しない。実機へ接続しない。**

## 基準構成

- N02: WSL2 / Ubuntu 22.04 / ROS 2 Humble（APT） / CycloneDDS
- Unitree `unitree_ros2`: `668d1ec5a05d1c38d3306bdca7d59f2ba3581a88`
- Unitree `unitree_mujoco`: `1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d`
- Python環境：`~/DTEAM_GO2/envs/go2_sim`（MuJoCo 3.17.0、CycloneDDS Python 0.10.2、pygame 2.6.1）
- SDK2 Python源码：D班 `vendor/unitree_sdk2_python`
- ROSメッセージ：公式 `cyclonedds_ws`のビルド済み`unitree_go`等

## 実行と終了

```
cd ~/DTEAM_GO2/PhysicalAI_GroupD
bash simulation/GO2_VERIFY.sh
```

正常終了時：`R7-H_VERIFY_PASS`。異常終了時：`R7-H_VERIFY_FAIL`と証拠ディレクトリ。Ctrl+Cや端末を閉じる操作では検証が中断される。Viewerが残る場合はそのウィンドウを閉じる。プログラムは自分が起動したBridgeプロセスだけを停止し、他のRobot/ROSサービスを停止しない。

## 構成

- `../GO2_VERIFY.sh`: 前提確認、公式Bridge起動、各検証、ログ、終了処理
- `verify_sdk.py`: SDK2側 `rt/lowstate` を3件受信
- `verify_ros.py`: ROS 2側 `/lowstate` と `/sportmodestate` を各3件受信

証拠：`~/DTEAM_GO2/evidence/R7_official_interface/YYYYMMDD_HHMMSS_PID/`

`baseline.txt`, `preflight.log`, `bridge.log`, `sdk.log`, `ros.log`, `git_status.txt`, `status.txt`。失敗の場合もログを消去しない。実行時の環境・結果を追跡できる。

## 境界と既知の問題

- DDS Domain 1 / `lo` 専用。大学Go2実機（Domain 0 / 有線NIC）の接続確認ではない
- 仿真の状態読取検証であり、Go2の歩行能力、安全性、アクション制御、LiDARや実機運動APIの動作保証ではない
- MuJoCo ViewerはWSLg GUIを要求する。既知のViewer終了時クラッシュの可能性があるため、終了コードとログを確認する
- `ROS_LOCALHOST_ONLY=1`とRMW等はスクリプトのプロセス内でのみ有効であり、システムを永続変更しない
- 公式2リポジトリのコミットが変わった場合、既知の有効版と混同しないよう事前検査で停止する
- 既存の `simulation/run.sh`（PD A/Bテスト）や大学 `master` の成果を変更しない

## 判定

R7-D、R7-E、R7-Gは対話で各々PASS済み。**この新規統合スクリプトR7-HはN02での実行が完了するまでNOT TESTED**。実際の`R7-H_VERIFY_PASS`ログが出るまで正式PASSとしない。


## R7-H 統合検収結果

- 検収日：2026-12-01 JST
- 有効版：GO2_VERIFY.sh Rev0.2
- SDK2 LowState：3件受信 PASS
- ROS 2 LowState：3件受信 PASS
- ROS 2 SportModeState：3件受信 PASS
- 総合判定：R7-H_VERIFY_PASS
- 証拠：N02 evidence/R7_official_interface/20261201_133656_4966
- 実機制御・歩行制御：NOT TESTED
- Rev0.1：ROS環境source時のset -u競合によりFAIL、修正済み
