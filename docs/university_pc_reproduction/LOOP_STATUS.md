# 大学PC Native施工状態

**追加監査更新:** [40要件の照合・R2補修](RECREATE_SIM_20261215_AUDIT.md)。初回L23の引渡しPASSには通常入口の検証不足があり、4不備を新規コピーで修正した。P02終端gapは既存ログから補完したが、開始直前の同期状態/個別事前指紋は欠記録として残す。以下の表は初回の機能判定で、R2の全工程を再検収した表ではない。

更新: 2026-12-15 JST。[最新の詳細報告](RECREATE_SIM_20261215_REPORT.md)。新規作業先は`artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23`。

| Loop | 現在の判定 | 結果 |
|---|---|---|
| 旧L10 / ENV-06 | PASS（再評価） | 新指示の開始基準ΔXで旧2試行を再評価。再走行なし |
| L13〜L17 | PASS | 原本・共通基盤・Native Vulkan LLM・第四部観測/非dispatch連携 |
| L18 | FAIL | 最終ΔX0.499826m。後続運動2件を中止、拒否試行完了 |
| L19 | PASS | 静止4場面・7ray・実ROS/更新/失効 |
| L20 | FAIL | 連携は成立、DのLLM出力が140tokenで未完了 |
| L21〜L22 | PASS | 第六部の非運動P01・静止P02、時刻/鮮度/正常回収 |
| L23引渡し | PASS | 報告・通常入口・再構築/可搬入力・manifest整備 |
| 第六部正式P04 | BLOCKED | Royの別途明示承認なし。未実行 |
| 旧L12 / ENV-09 | BLOCKED | 班承認・実担当ノード統合証拠なし |

以下は12月13日時点の旧L01〜L12の判定記録。座標基準の回答待ちは新L13で解消済み。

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
