# 個人PC環境再現 検収報告

- 対象PC／実施者／日時／タイムゾーン
- OS／WSL／Ubuntu／CPU／RAM／空き容量／Viewer対応
- Python／Git／CMake／ROS・RMW／SDK・MuJoCo
- Repo URLと固定commit、Release tagと資産名、SHA-256、導入版差
- 新規Workspaceと証拠の絶対保存先
- 総合判定、構築範囲、残件、対応責任者または必要条件

| Gate | Rev1.0基準 | 対象PCの実測・終了コード | 判定 | 証拠・残件 |
|---|---|---|---|---|
| ENV-01 | Python 3.10系、Humble、SDK2 Python 1.0.1、import／pip check、版差 |  |  |  |
| ENV-02 | 固定commit、全指定SHA一致、必要資産 |  |  |  |
| ENV-03 | SDK LowState、ROS LowState、ROS SportModeState各3件以上・正常終了 |  |  |  |
| ENV-04 | 仮想隔離、Controller active、12関節、odometer／IMU有限値 |  |  |  |
| ENV-05 | FIXEDSTAND 6秒、最後3秒のZ変動・水平変位各0.005 m以下 |  |  |  |
| ENV-06 | 独立2回、最終X 0.50〜0.53 m、最大横偏差0.10 m以下、前進8秒以内 |  |  |  |
| ENV-07 | 中立→物理立位、最後1秒の最大水平速度0.01 m/s以下。観測不可はFAIL |  |  |  |
| ENV-08 | 残留なし、再起動でENV-04を満たす |  |  |  |
| ENV-09 | 原本Schemaと実ROS。試験ノードと担当統合を別記。契約承認・担当統合不足はBLOCKED |  |  |  |

| 試行 | 最終X・横偏差 m | 前進秒 | 最後1秒の最大水平速度 m/s | Z・Roll/Pitch・鮮度・物理立位 | 終了コード・証拠 |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |
| 2 |  |  |  |  |  |

## 共通契約

オフライン件数と原本SHA、試験用5 Topicの送受信結果、D班承認の証拠、実担当ノードの統合結果を個別に記録。

## 失敗と未検証事項

対象PCの実測のみ。FAIL／未検証／BLOCKEDの理由、影響、対応案を記入。異常時安全停止の適用範囲を記録する。
