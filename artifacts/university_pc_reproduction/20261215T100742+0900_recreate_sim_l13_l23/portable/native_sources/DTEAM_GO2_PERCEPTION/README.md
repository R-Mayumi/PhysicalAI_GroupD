# 第五部｜SCAN_01静止Perception参照実装

P01採用結果は7方向距離観測、A〜Dの4場面、DetectionResult 5/5 ROS送受信一致、World State更新4件／失効4件です。LLMの判断を収録した基準機検収は静止条件です。単回の非交差や7方向測距から移動回廊全体の安全性は判定できません。

| 用途 | 採用入口 |
|---|---|
| Windows/WSLの基準起動 | P01_SCAN_01/P01_START.ps1 → SCAN_01.sh prepare/run |
| 隔離下の運転 | src/isolated.sh → simulator.py、transport.py、planner.py |
| 停止 | SCAN_01.sh stop SESSION（セッション内のstop.request） |
| 検収 | SCAN_01.sh verify SESSION → src/evaluate.py（出力 verified/） |
| 証拠・契約 | evidence/P01/P01_REPORT.md、P01_ACCEPTANCE_MATRIX.md、PERCEPTION_INTERFACE.md |

第三部のMuJoCo Python 3.17.0、共通Schema、ROS 2 Humble、DDS、契約Python、採取／検収ツールと、第四部の固定planner_interface.py、LLM、mailbox規約が必要。Native作業コピーでConda ROSと専用MuJoCo Pythonを分けて解決し、共通NodeをABIの合うPythonで実行する。4場面の条件はsrc/simulator.pyにあり、scan_go2.xml／scan_scene.xmlはl01.xmlなどから起動時に作業コピーへ生成する。原本展開領域で起動しない。

Native移植後は未使用の英小文字・数字・ハイフンのセッション名でprepare、隔離外Native mailbox worker準備、run、必要に応じ別端末のstop、verify。観測、raw wire、旧状態失効、LLM往復、回収を検収する。隔離は専用PID/network namespaceでloopbackのみ。Plannerが選択した技能を運動へ接続する経路は設けない。
