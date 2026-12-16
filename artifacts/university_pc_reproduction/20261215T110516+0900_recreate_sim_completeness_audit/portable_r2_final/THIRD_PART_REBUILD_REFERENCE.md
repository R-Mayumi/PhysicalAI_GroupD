# native移植版の再構築・通常運用

更新: 2026-12-13 05:41 JST

対象はこのUbuntu24.04大学PCの第三部。Ubuntu22.04/APT Humble標準への一致や別PCでの完全再現は検証していない。既存の作業先で構築スクリプトを再実行するとappend-onlyログの重複検査で停止する。新しい利用者所有ext4作業先を用意し、以下の順で構築する。

1. `session.json`の2 ZIPをCRC/パス検査し、新規作業先に展開する。第三部の既知SHAは `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b`。指示書ZIPのSHAは受領時の観測値であり配布元期待値の代用ではない。
2. `sources/git/`の5 bundleから固定commitをcheckoutする。版は元ZIPの`evidence/S02/source_manifest.tsv`。SDK Pythonの公式tarはroot wrapperなし、MuJoCo tarには`mujoco-3.3.6` wrapperがある。`sources/r9_mujoco_cpp/`を別のruntime候補へ複写し、MuJoCo/modelの相対linkを作る。既存Bは読取り参照のまま維持する。
3. GLFW3.3.6、GL開発header、cap/dw/elf開発依存は`downloads/`の検証済みdebから`dpkg-deb -x`で独立prefixへ展開する。sudo/apt installは不要。取得URL・SHAは各JSON。既存underlayの全629 package版/URL/SHAは`evidence/read_only_underlay_conda.lock.json`、必要なC++ライブラリは`dependency_inventory.json`。
4. `control_dependency_sources.json`、`dependency_sources_manifest.json`、`helper_tarballs_manifest.json`で固定したROS公式ソースを独立配置する。EmPy3.3.4/typeguard4.4.4は`prefix/python_deps`にのみ導入する。既存EmPy4やCondaのpackageを変更しない。
5. SDKを`-DBUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=<new>/r9_sdk2`でconfigure/build/installする。SDKは同梱配布libの配置である。公式rosidl_dds0.8.1を独立prefixへ構築後、そのprefixとEmPy3.3.4を使い、固定Unitreeの`unitree_api/unitree_go/unitree_hg`をcolconで構築する。`--merge-install --executor sequential -DBUILD_TESTING=OFF -DPython3_EXECUTABLE=/home/scg-hp2/miniforge3/envs/ros_ai/bin/python`、compile job上限2。sandboxでcolconの子プロセス待ちが停止する場合は同一ユーザーの通常ホスト端末で行う。
6. tcb_span/tl_expected1.0.2、RSL1.1.0、parameter_traits/generate_parameter_library0.5.0、backward_ros1.0.8を独立`control_deps`へ構築する。実行された成功コマンドは`l07_helper_*`/`l07_parameter_generator_python_install`。旧ament helperの独立コピーへ`patches/l07_ament_version_header_all.patch`を適用し、そのCMake DIRを明示する。base helperは書き換えない。
7. ros2_control2.54.4、realtime_tools2.15.1、control_msgs4.8.0、ros2_controllers2.54.1から必要15 package、xacro2.0.13を構築する。最終成功設定は`l07_controls_retry03`。native開発headerのinclude、`-include stdexcept`、共有libと実行ファイル双方の`-L<native_dev>/usr/lib/x86_64-linux-gnu`、独立ament helper DIRを指定する。
8. MuJoCo C++3.3.6 Simulatorは`patches/l06_gcc13_cstdint.patch`だけをruntimeコピーへ適用する。最終CMakeは`l06_sim_configure_retry02`。GL headerは`-I<glfw>/usr/include`、Condaの汎用includeは`-idirafter`に置く。DDSのheader/libはSDK同梱版を優先する（古いConda DDSとの混用を避ける）。SDK lib→GLFW lib→Conda libのlink検索順を維持する。scene、mesh、gain、物理設定は変えない。
9. 固定Guide2fb5ca6…を`--packages-up-to unitree_guide_controller hardware_unitree_mujoco go2_description keyboard_input`で6 package構築する。成功コマンドは`l07_guide_build`。`control_env.py`と`build_guide.py`にprefix/ABI/検索順の実設定がある。
10. `patches/native_ros.sh.patch`と`patches/native_GO2_VERIFY.sh.patch`を新規候補のみに適用する。native loaderはread-only Conda＋独立overlayを選び、R7のROS Pythonを3.10へ向ける。R7=Cyclone、Controller/契約=Fast DDSを別セッションで使い、ROS_LOCALHOST_ONLYによるlo二重指定に注意する。
11. 今回の`envs/go2_sim`/`go2_contract`は同じPCの旧Bにある検証済みvenvへのlink。旧Bを移動/削除する場合、新PCでは独立venvを原本lockと公式固定SDK sourceから作り直し、pip check/import/版/契約試験を検証する。既存venvを別PCへ丸ごと移植しない。
12. 原本`tools/r1_drive.py` SHA=`6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1`とSchema SHA=`cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe`を照合。L03→L04/L05→L06→L07→L08→L09→L10、独立再起動L11、最終契約L12を行う。失敗は別試行へ保存し、座標基準未解決のまま総合PASSにしない。

## 今回の通常起動・停止

通常端末1:

```bash
cd '/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD'
bash SIM_START.sh
```

別の通常端末2:

```bash
cd '/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD'
bash SIM_STOP.sh
```

完全停止後だけ、固定技能を使う配布検収器:

```bash
cd '/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD'
S07_R1_OBSERVE=1 bash SIM_VERIFY.sh
```

公式通信: `bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。取得通信と実行通信は分け、各仮想試験はuser/PID/network namespace、loのみ、外部default routeなし、Domain1/localhost1で実施。SDKのためにホスト全体へLD_LIBRARY_PATHやDDS設定を永続exportしない。Viewerの表示は同じユーザーのWayland/XWayland sessionを使い、xhost等の制御を緩めない。

ログ: 公式通信は`evidence/S04/official_runs/`、通常/検収は`evidence/S06/runs/`。後者の`verification_summary.json`は配布コードのΔX判定で、指示書の絶対世界X判定とは区別する。

## 実測と制約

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

立位・停止・再起動は成立。絶対世界Xを正式基準にするなら、固定技能/検収器との整合が必要。既存閾値・固定技能を無断変更しない。ENV-09はD班承認と実担当ノード統合の証拠が別途必要。管理権限、サービス停止、時刻設定変更、実機接続、外部推論API、GitHub pushは行っていない。

参考: [ros2_control Humble公式構築手順](https://control.ros.org/humble/doc/getting_started/getting_started.html)、[ROS公式indexのrosidl_generator_dds_idl](https://index.ros.org/p/rosidl_generator_dds_idl/)。実際に採用した版とハッシュはローカル台帳を正とする。
