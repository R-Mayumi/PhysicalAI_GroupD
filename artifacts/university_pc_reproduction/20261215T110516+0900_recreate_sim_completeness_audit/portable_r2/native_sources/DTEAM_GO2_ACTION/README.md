# 第六部｜ACT_01採用実行資産

参照実装はPARTIAL_VALIDATED、A03総合FAIL。Rev0.6正式T01 PASS（ΔX 0.510345 m、最大横偏差0.060558 m、正入力4.299654 s、終端最大速度0.001507 m/s、停止・実立位確認）。T02 FAILは回廊条件不成立後の継続拒否とFAILED返却。T03 BLOCKED。異常時物理停止・正常終了・3試行再現性は未成立。

| 用途 | 採用入口 |
|---|---|
| 非運動P01 | evidence/A03_R04/implementation/p01.sh、check_p01.py、preflight_responder.py。源流のA02 fixture試験 tests/run_isolated.sh と tests/non_motion.py も収録 |
| 静止P02 | evidence/A03_R06/implementation/run_trial.sh の debug モード → supervisor.sh prepare → check_p02.py と check_times.py |
| 正式入口 | evidence/A03_R06/implementation/run_acceptance.sh → run_trial.sh formal → supervisor.sh → src/ros_node.py／client.py → 第三部固定技能 |
| 停止・回収・検収 | supervisor.sh のINT/TERMと lifecycle.sh。verify_formal.py、wire_check.py。分析依存はA03_R05のanalyze.py |
| 固定資産 | A02のadapter.py／executors.py／ros_node.py、Rev0.6実装、ACT_01_FINAL報告と固定台帳 |

第三部のSchema、固定C++ Simulator/scene、Guide Controller、r1_drive.py、状態記録・採取を参照。既存Workspaceと原本を変更せず、受領側作業コピーのWindows/WSL固有パス、Conda ABI、試行出力を解決する。P01 / P02 を現地で検収し、正式に入る場合は現地構成を凍結する。旧PASSファイルや旧正式試行のディレクトリを新しい検収へ流用しない。採用時の時刻条件を設計資料に記録する。N02で一時停止したsystemd-timesyncdは復元済み。Nativeでは通常の同期状態で観測し、時刻設定の変更なしでの再現は未検証から開始する。

採用試行の具体的な引数は run_trial.sh の p02-01 debug（非dispatch）と a03-r06-t01 formal（既存ゲート成立後）、正式連続は run_acceptance.sh。既存ScriptはN02の絶対パスと凍結台帳を使用するので、原本展開先から直接起動しない。停止指令の送信と物理停止確認を分離し、観測不能時の stop_confirmed は成功扱いしない。回廊、鮮度0.6秒、ΔXと静止条件は既存値を維持する。
