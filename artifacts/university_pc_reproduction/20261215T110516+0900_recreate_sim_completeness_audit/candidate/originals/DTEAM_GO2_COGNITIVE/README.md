# 第四部｜L07認知行動原型の移植資産

基準はL02同一Simulator観測、L06固定4B PlannerとSkill ID、L07監督・検収です。基準機の成果区分はPARTIAL。固定目標で3/3の連続した閉ループ証拠を取得し、L07-G04はFAIL。自然言語の移動禁止、完了済みの再要求、異常時物理停止に未対応項目があります。

| 用途 | 採用入口 |
|---|---|
| N02起動・停止・正式検収 | l07/PROTOTYPE_START.ps1、l07/PROTOTYPE_STOP.ps1、l07/PROTOTYPE_VERIFY.ps1 |
| 隔離・実行・集計 | l07/prototype_wsl.sh → l06/stage/tools/sim_session.sh → l06/live.py → l07/session_result.py |
| 観測Simulator | l06/stage/r9_mujoco_cpp/observe/{CMakeLists.txt,config.yaml,src/} と同階層の unitree_robots/go2/l01.xml |
| Planner | l06/planner_interface.py。L05-B入力の構成とL02幾何は live.py と l02/ 以下 |
| 単体オフライン | l06/interface_checks.py。既存Schemaで6件の拒否と3技能のbindingを確認 |
| 旧証拠 | evidence/L07/L07_REPORT.md と L07_ACCEPTANCE_MATRIX.md。旧台帳・リンクの一部はN02に保全 |

受領側はハッシュ照合後、Native作業コピーで第三部参照を接続する。契約専用PythonとSchema実パスを指定し、<code>"$CONTRACT_PY" l06/interface_checks.py "$SCHEMA" "$NEW_EVIDENCE/interface.jsonl"</code> を実行（出力ファイルは未作成）。次に observe/mujoco を第三部 C++ 3.3.6 の配布rootへ作業コピー上で接続する。observe を作業ディレクトリとして <code>cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -Dunitree_sdk2_DIR="$SDK2_CMAKE_DIR"</code>、<code>cmake --build build --target unitree_mujoco -j2</code> を実行し、リンク解決を記録する。

第四部のstageに置くGuide Controller overlay、Unitree ROS overlay、SDK2は外部参照。Conda対応、Native mailbox worker、起動・停止の所有境界を引渡しの移植ノートに沿って接続し、運動経路を開く前にfreshness、非運動、隔離を確認する。観測と認知の監督停止はセッション固有 stop.request と所有PID。固定0.5 m技能、閾値と原本Schemaは第三部を参照する。
