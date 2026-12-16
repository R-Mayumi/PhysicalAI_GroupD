# sim-to-real Rev0.2 施工状態

入力: Downloads/sim-to-real.zip。旧Bと原本は保全。各Loopの証拠は evidence/、報告は reports/。

| Loop | 状態 | 証拠・次の作業 |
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

詳細証拠と再開作業先: `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02`。

次: 距離基準の回答/根拠を記録しENV-06を再判定。ENV-09は班承認と実担当ノード統合の証拠が必要。既存固定技能・閾値を改変して合格にしない。最終計測と終了監査は完了しており、通常の再検証を無条件に繰り返さない。
