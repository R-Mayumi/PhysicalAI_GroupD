# Unitree Go2 第三部 native移植・検収報告

**追加監査の最新情報:** [Recreate SIMの調査漏れ・R2補修](RECREATE_SIM_20261215_AUDIT.md)。以下の第三部の原判定は保全し、第四〜六部の入口・証拠完全性に関する補足は監査報告を参照する。

**2026-12-15追記:** [Recreate SIM 第四〜六部の最新報告](RECREATE_SIM_20261215_REPORT.md)を追加した。新L13指示が開始位置基準ΔXを明示したため、旧2試行は再走行せずENV-06/L10 PASSと再評価した。以下の絶対世界X/回答待ちは12月13日の歴史記録で、現在の残件ではない。旧証拠・判定当時の記録を保全し、ENV-09の班承認・実担当統合はBLOCKEDを維持する。

更新: 2026-12-13 05:41 JST / 入力指示: sim-to-real.zip Rev0.2（2026-12-11） / branch: investigate/sim-to-real

**固定立位・0.5 m前進・停止は動作し、配布検収器は独立2回ともPASSした。総合判定はBLOCKED。** 指示書の「最終世界X」と固定技能のΔX判定に差があり、絶対座標条件は未達として保持する。ENV-09の班承認・実担当ノード統合も未確認。基準を変更して全体PASSとはしていない。

前回不足していたROS生成器、C++描画依存、Controller依存を既存環境を保全した独立prefixへ整備した。既存Bの証拠manifest、固定source、技能/SchemaのSHA一致を最終監査済み。過去報告は[12月10日の記録](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)、現在の再開点は[LOOP_STATUS.md](LOOP_STATUS.md)、残件は[不足物・不明事項](MISSING_ITEMS_AND_OPEN_QUESTIONS.md)。

## 作業先と入力

- 新規ext4作業先: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02`
- 動作確認済みWorkspace: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD`
- 指示書ZIP: `/home/scg-hp2/Downloads/sim-to-real.zip`、14文書、受領SHA `3693fc3d8c873ddefda0ea89ffb28bc128689aabb94336e5a0b52eabb923bfc1`（観測値）。
- 第三部ZIP: `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`、既知SHA `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b` と一致。再受領不要。
- 各Loop報告: 作業先の`reports/L01_REPORT.md`〜`L12_REPORT.md`。コマンド/終了コード/失敗ログは`evidence/commands.jsonl`と各stdout/stderr。入力原本・過去の失敗を上書きしていない。

## 実測

| 項目 | 試行1 | 試行2 | 基準・読み方 |
|---|---:|---:|---|
| 固定技能の移動量 ΔX [m] | 0.503088 | 0.512475 | 0.50〜0.53 |
| 最大横偏差 [m] | 0.050065 | 0.056927 | 0.10以下 |
| 前進時間 [s] | 4.333015 | 4.337174 | 8以下 |
| 終端1秒の最大水平速度 [m/s] | 0.00004620 | 0.00006242 | 0.01以下 |
| 最終traceの絶対世界X [m] | 0.435176 | 0.445203 | 指示書を絶対座標と読むと未達 |
| 物理立位復帰 | 確認 | 確認 | FSM表示だけで判定していない |
| 配布検収器 | PASS | PASS | ENV-04〜08を同梱コードで判定 |
| 隔離・回収 | PASS | PASS | 外部経路なし、残留process/待受0、PCAP drop0 |

単独立位の6秒観測は6001 sample。最後3秒の水平変位 **0.000967 m**、Z変動 **0.000302 m**（各0.005 m以下）。高さ0.386760 m、roll約0度、pitch約-1.641度。停止後の独立再起動でもactive/12関節/odometer/IMU/固定立位が再成立した。

Viewerは表示、所有windowだけの800×600へのresize、1280×800への復元、正常停止を確認。[実画面（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/evidence/l11_viewer_restart/viewer_fixedstand.png)。通常起動とSIM_VERIFYは重ねていない。

公式R7通信はSDK LowState/ROS LowState/ROS SportModeState各3件。最終native構成の原本契約は19/19、試験用ROS 5 Topic/10件はUTF-8原文一致・正常受理/不正拒否。実担当ノード統合の結果ではない。

## 距離基準の差

指示書L10の表記は「最終世界X 0.50〜0.53 m」。一方、固定技能は開始時の`start=latest`から`dx=latest[0]-start[0]`を計算し、`dx>=0.50`で前進を止める。配布検収器もDELTA_Xを評価する。今回、立位開始の絶対Xは約-0.071 mで、終端traceの絶対Xは0.435176/0.445203 mだった。

配布検収器の2 PASSは保持しつつ、指示書を絶対座標と読む場合のENV-06はFAILとした。利用者へ「絶対X」か「開始位置からの移動量ΔX」かを確認中。固定技能、model初期位置、gain、閾値、検収器を変えて帳尻を合わせていない。回答/配布元判断と適用根拠を記録してから正式判定を更新する。

## 構築と互換差分

| 項目 | 今回の構成 |
|---|---|
| OS/ROS | native Ubuntu24.04.5、read-only Conda Humble、rclcpp16.0.3/rclpy3.3.7。Ubuntu22.04/APT標準一致ではない |
| Python | 同じPCの旧BのPython3.10.13専用venvを読取り再利用。SDK1.0.1、MuJoCo Python3.17.0、契約jsonschema4.23.0 |
| C++依存 | GLFW3.3.6、yaml-cpp0.7、Boost1.78、fmt9.1、Eigen3.4、GCC13.3。system/Conda更新なし |
| ROS Message | 公式rosidl_dds0.8.1＋独立EmPy3.3.4、固定Unitree ROS2 668d1ec…の3 package。Fast/Cyclone各4型12件の全field一致 |
| SDK/Simulator | SDK固定b7fec60…の配布lib配置・実リンク/局所通信。固定Unitree MuJoCo1eb6642…＋MuJoCo C++3.3.6、fixed scene/mesh |
| Controller | ros2_control/Controller Manager2.54.4等15 package、固定Guide2fb5ca6…の6 package |

主な差分はjstestの標準header追加、DDS header/lib検索順、古いamentのversion header生成順、GCC13用stdexceptとlibcap検索パス、native ROS loaderとR7のPython実行パス。制御則・gain・物理設定は不変。SCHED_FIFOの権限不足警告は残るが、管理設定を変更せず通常policyで約1000 Hzの状態を実測した。

固定Git sourceは4 upstream全て`git diff --exit-code`で不変。配布runtime entry17件の内容差分は`env/ros.sh`と`PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`の2件で、差分と元ファイルを保存した。生成器やテストharnessの失敗も全ログに保持。取得元/版/SHA/ライセンスは`evidence/dependency_inventory.json`、全Conda lockは`read_only_underlay_conda.lock.json`。

## LoopとENVの判定

| Loop | 判定 | 結果 |
|---|---|---|
| L01 | PASS | 固定入力・新規ext4作業先・native経路確定。隔離とEGL描画成功。L01報告と依存台帳を保存済み。 |
| L02 | PASS | 固定Python依存・pip check成功。GLFW3.3.6/yaml-cpp0.7/Boost1.78/fmt9.1/Eigen3.4を実compile/link/run。GL開発headerも独立prefixへ配置。 |
| L03 | PASS | 読取り専用Conda Humble/Fast DDS。隔離内5 Topic/10件の原文・型・QoS・意味検査成功。回収はnamespace evidence参照。 |
| L04 | PASS | 固定3 package・必要型列挙/import/serialize成功。Fast/Cyclone各4型12件の全フィールド一致、隔離・回収確認。 |
| L05 | PASS | 固定SDK C++配置・最小実リンク/実行・局所DDS送受信とPython1.0.1送受信に成功。隔離回収はl05_isolated/cleanup.json参照。 |
| L06 | PASS | MuJoCo3.3.6 C++固定scene起動、SDK LowState/Sport各30件以上・12関節/IMU有限。配布停止方式SIGTERMで回収。受動試験で立位判定なし。 |
| L07 | PASS | 固定Guide6 packageと依存15 package構築、隔離内load/configure/activate、2 controller active、12関節/odometer/IMU有限を確認。立位はL09。 |
| L08 | PASS | R7公式入口のSDK LowState・ROS LowState・ROS SportModeState各3件以上を確認。L07のactive/有限状態と合わせENV-03/04成立。 |
| L09 | PASS | 配布SIM_START/STOPで固定立位6秒、最後3秒の水平/Z変動各0.005m以下。実姿勢・Viewer表示/resize/終了確認。 |
| L10 | FAIL | 配布検収器は独立2回PASS（ΔX=0.503088/0.512475m）。指示書を絶対世界Xと読むと0.435176/0.445203mで未達。基準の回答待ち。 |
| L11 | PASS | 通常Viewerの表示・resize/復元・停止、独立再起動後ENV-04/固定立位を確認。全体の正式収束はL10の座標基準確認待ち。 |
| L12 | BLOCKED | 最終構成で契約19/19・5 Topic/10件と回収/保全監査PASS。ENV-06の座標基準確認、ENV-09の班承認・実担当統合が未解決。 |


| Gate | native移植版 | 根拠・限界 |
|---|---|---|
| ENV-01 | PASS | Ubuntu24.04/Conda Humbleのnative移植版。APT Humble標準環境の一致ではない |
| ENV-02 | PASS | 受領ZIP既知SHA、固定資産33件、固定Git sourceの一致。入口互換差分は別manifest |
| ENV-03 | PASS | R7公式入口でSDK LowState/ROS LowState/ROS SportModeState各3件 |
| ENV-04 | PASS | namespace隔離、2 controller active、12関節/odometer/IMU有限 |
| ENV-05 | PASS | FIXEDSTAND6秒、最後3秒水平/Z変動各0.005m以下 |
| ENV-06 | FAIL | 指示書の最終世界Xを絶対座標として読む場合。配布検収器2/2 PASSとは区別し、回答まで絶対座標条件のFAILを保持 |
| ENV-07 | PASS | 独立2試行とも物理立位復帰、終端1秒最大水平速度0.01m/s以下、鮮度 |
| ENV-08 | PASS | 通常停止、独立再起動でENV-04再成立、記録した13隔離ケースの終了時回収確認 |
| ENV-09 | BLOCKED | 原本契約19/19、試験用5 Topic/10件はPASS。D班承認・実担当ノード統合の証拠なし |


## 起動・停止と再開

通常端末1:

```bash
cd '/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD'
bash SIM_START.sh
```

別端末で同じディレクトリから`bash SIM_STOP.sh`。完全停止後の配布検収器は`S07_R1_OBSERVE=1 bash SIM_VERIFY.sh`。公式通信は`bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。いずれも仮想専用のnamespace隔離を保つ。配布検収器のPASSだけで絶対世界X条件の成立とはしない。

通常/検収ログはWorkspaceの`evidence/S06/runs/`、公式通信は`evidence/S04/official_runs/`。再構築手順・最終compile/link/prefix設定は作業先の`REBUILD_AND_OPERATE.md`と各script/commands.jsonl。今回のvenv linkは旧Bの移動/削除で切れるため、その場合は原本lockから独立venvを再生成する。

最終監査で旧B manifest・固定資産33件・固定Git source一致、今回の所有process残留0、記録した13隔離ケースの終了時回収を確認。NTP=yes/同期済み、timesyncd active/running。管理設定・時刻・サービスを変更せず、実機、外部推論API、第四〜七部の実装、GitHub pushは実行していない。生ログ/PCAP/画像はローカル作業先に保持し、自動共有していない。
