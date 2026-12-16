# Project 04：Unitree Go2 — L15 Native LLM Runtime

Rev0.1｜2026-12-13｜大学PC Codex用

## 目的・前提
固定Qwen3.5-4Bを大学PCのローカル推論で実行する。

前提：L13（モデル台帳）。独立作業は先行可。

## 施工手順
1. DEPENDENCY_INVENTORY.md記載の固定rev f9f88ac3e234be915e23811a6d28ea287bdb927eのGGUFを既存正規資産優先で取得。2,707,513,696 bytes、SHA 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418cを照合。別モデル代用なし。
2. llama.cpp候補59b716523f1ba73be12a9f0f51eb4c072b7fa523を独立取得し、完全commit・build flags・ライセンス・生成物SHAを記録。Vulkan headers/loader/glslc不足は独立prefixで解消。CMake Release GGML_VULKAN=ON、llama-serverを構築。Windows DLLは使わない。Vulkan不成立ならCPU版を別条件で構築・検収し、性能同等と称さない。
3. 127.0.0.1:19677のみ（競合時は他者を止めず設定差分を記録）、alias l06-qwen、ctx4096、threads5、parallel1、gpu layers99、no-warmup、UI/MCP proxy無効、reasoning-budget0 / reasoning-format deepseekを原本とCLIで確認。CPU時gpu layers0等の差分を明記。
4. /health、/props、/v1/chat/completionsで原本API body（temperature0 seed42 max_tokens140 cache_prompt false enable_thinking false strict JSON Schema HTTP80秒）を実測。生応答、thinkingの有無、終端理由、JSON検査、ロード/推論時間、RAM/GPU、同時稼働余裕を記録。擬似応答で実LLM成功にしない。CLI差分は意味を維持できる場合のみ記録して適用。

## 検収・次工程
固定GGUF一致、native server実推論・strict schema・80秒以内の必要応答・停止回収が成立。CPU/Vulkan構成差を明記し、Windowsバイナリ同一性は主張しない。

## 共通施工規則（全Loop適用）
- 総論・一括指示・同梱設計入力・各実行ZIPのREADME、固定GitHub施工原本を読んで実行する。調査だけで終了しない。既存第三部と受領原本を読取り保全し、独立Native作業コピー、試行別の新規出力を使用する。
- 調査→原因仮説→最小施工→実測→判定→原因修正→再検証を実行する。同一原因の修正候補は原則3回まで（提案上限）。同じ操作の反復は禁止。失敗ログを保持し、別の根拠ある経路へ切替可能。正式試行は合格まで反復しない。PASS後は追加指示なしで依存成立済みの次工程へ進む。外部阻塞があっても独立工程を続行する。
- 独立prefix内の依存取得・構築・互換patch・実行を許可する。管理者操作、大学設定・既存サービス・時刻同期変更、他者プロセス停止、実機接続/探索/指令、外部推論API、D/Fアクセス、GitHub pushは禁止。取得時のネットワークと仮想試験を分離する。運動試験は専用user/PID/network namespace、loのみ、IPv4/IPv6外部経路なし、Domain 1、LOCALHOST_ONLY=1、所有プロセス・ソケットのみ回収。隔離不成立なら運動禁止。推論はホストloopbackとファイルmailboxのみで接続。
- 固定モデル・Scene・技能・Schema・制御則・gain・物理閾値・失敗判定を変更して合格にしない。互換差分、原本SHA、現地生成物SHAを分離。旧PASSファイルを現地証拠に流用しない。実測不合格はFAIL、前提不足はBLOCKED、未測定は未検証。基準機の判定と現地判定を区別する。
- 作業rootをL13で確定し、LOOP_STATUS.md、reports/Lxx_REPORT.md、evidence/Lxx/<試行ID>/にコマンド・版・終了コード・原始ログ・計測・patch・回収を記録。終了時にmanifest、所有PID/UDP/TCP残留、原本保全を照合。外部阻塞は必要な資産/権限/操作・影響・再開条件を具体化する。
