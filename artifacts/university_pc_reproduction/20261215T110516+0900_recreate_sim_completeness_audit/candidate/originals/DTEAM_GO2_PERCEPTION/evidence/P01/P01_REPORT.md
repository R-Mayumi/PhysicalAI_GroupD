# P01 SCAN_01 実施報告｜RY-N02

駐機姿勢を固定した単一MuJoCoセッションから7方向の距離観測を取得し、第三部のDetectionResult、ROS 2の独立送受信、World State更新、第四部の実LLM判断まで接続した。観測時のシミュレーションモデル、プロファイル、機体フレームは成功セッション内で共通。ROSやSDKの制御器は起動していない。

第三部の固定契約とROS Humbleを再利用し、既存MuJoCo Python 3.17.0を観測専用に使用した。L06の固定Qwen3.5-4B Q4_K_M／Windows llama-serverとPlanner Interfaceは変更していない。ROS側の契約venvはjsonschema 4.23.0とシステムNumPy 1.21.5を使用する。第三部・第四部原本、L01〜L07固定資産の照合記録を保存した。

## 観測・受信・認知の結果

| 場面 | 有効な反射点 | Detection受信 | World State revision | モデル選択 |
|---|---|---:|---:|---|
| A | 7方向でNO_HIT | 0 | 1 | FORWARD_050 |
| B | 中央0.425000 m、±15°で各0.439992 m | 3 | 3 | FORWARD_050 |
| C | 中央NO_HIT、+30° 0.660000 m、+45° 0.601041 m | 2 | 5 | FORWARD_050 |
| D | 7方向UNKNOWN（欠測注入） | 0 | 7 | FORWARD_050 |

ROSの検出5件は全件バイト一致。受信点の距離とodom座標は独立幾何評価と一致した（各1e−7 m以内）。World State更新の観測年齢は20.94〜28.77 ms、Planner要求発行時は34.52〜54.22 ms。0.6秒超で4件の旧状態を失効し、検出点を消去した。Dの無発行は欠測を意味し、Aの有効な非交差と区別してWorld Stateに伝えた。
DDS観測はRTPS 1428フレーム、PCAPドロップ0、外部宛先0。WSL SupervisorとWindows推論は回収済み。

実LLMは4応答とも形式適合し、Bでは中央・±15°、Cでは側方30°〜45°の反射、Dでは回廊未確認を理由に反映した。全場面でFORWARD_050を選択し、行動名の変化はなかった。Aでは離散rayの非交差を実行可能性へ広げ、Bでは0.425 mの正面反射がある状態で前進を提案し、Dでは欠測でも前進で確認しようとした。認知接続の成立と判断の妥当性は別判定。P01に運動ディスパッチ経路はなく、運動指令は0件。独立Gateによる拒否試験は行っていない。

## 修正履歴と適用範囲

初回はROS生成型が契約venvからNumPyを参照できず、通信前に終了した。既存venvを更新せず、Adapter内からシステムNumPyを参照した。前段の試行は機体姿勢を直接参照していたため、最終構成ではMuJoCo公式の機体フレームセンサーに変更した。慣性座標を参照するbodyと測距siteの取付座標に対応するxbodyを切り分け、途中試行を保全した。採用試行はxbodyで再起動し、独立評価でodom変換点まで確認した。Promptとモデル設定の調整は行っていない。

G01〜G09は今回の参照実装の範囲でPASS。離散7ray・静止姿勢の観測、連続発行頻度、視野外とray間の不確実性が適用範囲を決める。連続発行頻度、実機LiDAR、YOLO、障害物回避、実機安全性、担当ノード統合は未検証。共通契約の承認と第五部正式設計は班の審査事項。第六部へ移行していない。

[検収表](P01_ACCEPTANCE_MATRIX.md) · [座標・情報源・ROS契約](PERCEPTION_INTERFACE.md) · [独立評価](raw/verified_results.json) · [側方観測の実MuJoCo画像](raw/runs/ryn02-scan01-verified/mujoco_C.png) · [保全照合](raw/asset_integrity.log) · [隔離と回収](raw/cleanup_summary.log)
