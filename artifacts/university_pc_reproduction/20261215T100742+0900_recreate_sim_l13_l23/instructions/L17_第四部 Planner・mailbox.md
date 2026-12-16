# Project 04：Unitree Go2 — L17 第四部 Planner・mailbox

Rev0.1｜2026-12-13｜大学PC Codex用

## 目的・前提
Windows/WSL bridgeをNative workerに移植し、非運動で契約を検証する。

前提：L13・L14・L15（L16は接続検査時）。独立作業は先行可。

## 施工手順
1. l07/PROTOTYPE_{START,STOP,VERIFY}.ps1、L06_RUNTIME.ps1、l06/run_windows.ps1、prototype_wsl.sh、session_result.pyの実行経路を読む。Windows Process/Job、wsl.exe、UNC、固定パスをNative所有PID・終了コードへ移植。
2. 隔離外workerからホストloopback serverへ接続。共有試行別mailboxで *.request をIDごと1回、*.started、*.answer、props.json、ready、doneを原本規約通り処理。answerは原子的rename、timeout、重複、古いファイル、異常応答、終了回収を検査。隔離側にhost HTTP経路を追加しない。
3. Planner拒否6件・binding3件を含む原本契約、状態鮮度、回廊、no-dispatchを確認。fixtureと実LLMを区別し、raw応答を補正して合格にしない。L07-G04の未成立（自然言語制約、完了済みgoal再入）を保全。正入力/dispatch 0。

## 検収・次工程
契約9件、mailboxの正常/異常系・実LLM応答・拒否・回収成立。G04の既知FAILは別記。

## 共通施工規則（全Loop適用）
- 総論・一括指示・同梱設計入力・各実行ZIPのREADME、固定GitHub施工原本を読んで実行する。調査だけで終了しない。既存第三部と受領原本を読取り保全し、独立Native作業コピー、試行別の新規出力を使用する。
- 調査→原因仮説→最小施工→実測→判定→原因修正→再検証を実行する。同一原因の修正候補は原則3回まで（提案上限）。同じ操作の反復は禁止。失敗ログを保持し、別の根拠ある経路へ切替可能。正式試行は合格まで反復しない。PASS後は追加指示なしで依存成立済みの次工程へ進む。外部阻塞があっても独立工程を続行する。
- 独立prefix内の依存取得・構築・互換patch・実行を許可する。管理者操作、大学設定・既存サービス・時刻同期変更、他者プロセス停止、実機接続/探索/指令、外部推論API、D/Fアクセス、GitHub pushは禁止。取得時のネットワークと仮想試験を分離する。運動試験は専用user/PID/network namespace、loのみ、IPv4/IPv6外部経路なし、Domain 1、LOCALHOST_ONLY=1、所有プロセス・ソケットのみ回収。隔離不成立なら運動禁止。推論はホストloopbackとファイルmailboxのみで接続。
- 固定モデル・Scene・技能・Schema・制御則・gain・物理閾値・失敗判定を変更して合格にしない。互換差分、原本SHA、現地生成物SHAを分離。旧PASSファイルを現地証拠に流用しない。実測不合格はFAIL、前提不足はBLOCKED、未測定は未検証。基準機の判定と現地判定を区別する。
- 作業rootをL13で確定し、LOOP_STATUS.md、reports/Lxx_REPORT.md、evidence/Lxx/<試行ID>/にコマンド・版・終了コード・原始ログ・計測・patch・回収を記録。終了時にmanifest、所有PID/UDP/TCP残留、原本保全を照合。外部阻塞は必要な資産/権限/操作・影響・再開条件を具体化する。
