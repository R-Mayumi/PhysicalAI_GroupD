# L07 検収表｜RY-N02

| Gate | 判定 | 根拠・制約 |
|---|---|---|
| L07-G01 | PASS | L06の実行コード・設定を実行前にハッシュ固定し、証拠と実行コードを照合。[固定一覧](raw/L06_FIXED.sha256) · [実行後の照合](raw/asset_integrity.log) |
| L07-G02 | PASS | 事前固定の3試行すべてを独立初期化し、全件を記録した。[計画](raw/trial_plan.md) · [全結果](raw/ryn02-fixed-repro/session_result.json) |
| L07-G03 | PASS | 3/3で実LLMの前進選択、正式Request、物理性能・停止・立位、同一タスクの実測FeedbackとTASK_COMPLETEを確認。暫定基準2/3以上。[連続証拠](COGNITIVE_LOOP_TRACE.jsonl) |
| L07-G04 | FAIL | 物理条件と形式の拒否を確認。自然言語の移動禁止と完了済み状態の再要求を汎用Admissionが拒否できない。固定Aフローの処理終端を維持。[Gate証拠](SAFETY_GATE_TRACE.jsonl) |
| L07-G05 | PASS | 実際の前進ディスパッチ、ライブのno-dispatch試験、固定Admission再生を識別。利用者制約と完了状態の未対応を明示。[責任分界](PROTOTYPE_ARCHITECTURE.md) · [再生結果](raw/admission_replay/replay_outcomes.jsonl) |
| L07-G06 | PASS | WindowsローカルのVERIFY入口が実測3試行とライブ拒否試験を実行して終了コード0。STOP入口を別の運動なし試行の推論中に実行し、WindowsとWSLを回収。意図した中断と正常完了を区別した。[停止確認](raw/ryn02-operator-stop/stop_wrapper_check.txt) · [再集計](raw/ryn02-operator-stop/session_result.reclassified.json) |
| L07-G07 | PASS | 実行入口・依存関係・コード・実測証拠と取得範囲を追跡可能にした。[構成・参照](PROTOTYPE_ARCHITECTURE.md) · [SHA-256](MANIFEST.sha256) |
| L07-G08 | PASS | L06の状態途絶、Context無効、中立Publish失敗、連続技能、物理停止の限界を保全して明示。[異常記録](raw/L06_abort_reference.log) · [操作手順と限界](README.md) |
| L07-G09 | PASS | 全5セッションをloの専用名前空間に隔離。外部ユニキャストとPCAP損失0。Owner以外のプロセスを対象とせず、終了時のUDP残留なし。Windows推論口を回収し過去資産を照合した。[試行監査](raw/trial_audit.json) · [原本保全](raw/asset_integrity.log) |
