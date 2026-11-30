# Go2 Simulation — D班

## 目的
Unitree公式MuJoCoモデルを使用し、Go2の物理演算と
Python関節制御を再現可能な形で検証する。

## 環境
- Ubuntu 22.04 LTS
- Python 3.10
- MuJoCo 3.17.0
- NumPy 2.2.6

## 構成
- go2_joint_ab.py : 12関節PD制御・A/B比較
- requirements.txt : 専用Python依存関係
- unitree_mujoco.commit : 公式モデルRevision
- run.sh : 統一実行入口

## 公式モデル
https://github.com/unitreerobotics/unitree_mujoco

モデルはD班Repositoryの外側に配置する。

配置先：
~/DTEAM_GO2/upstream/unitree_mujoco

## 起動
専用Python仮想環境を有効化して実行する。

    source ~/DTEAM_GO2/envs/go2_sim/bin/activate
    ./simulation/run.sh

期待出力：
GO2_JOINT_AB_PASS

## 検証済み
- Go2 MJCF読込
- 12 Actuator認識
- MuJoCo物理演算
- PD制御A/B比較
- Pythonコード再実行

## 未検証
- 安定歩行制御
- ROS 2 / DDS連携
- World State連携
- Go2実機制御

## 既知問題
WSLg環境でMuJoCo Viewer終了時にSegmentation faultが発生。
Headless物理演算は独立してPASS。

## 安全境界
Simulation専用。Go2実機へ指令を送信しない。
