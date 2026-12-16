# Recreate SIM 調査漏れの追加監査

40施工項目を照合し、通常STOP、終了済みready、HTTP異常本文、HTTP総期限の4不備を再現・補修。封印済みR1原本/runtime/evidenceは保全。追加Simulator/Controller/技能起動0、Go2接続0。

詳細はreports/REQUIREMENT_COVERAGE.mdとAUDIT_RESULT.json。workspaceのdocs/university_pc_reproduction/RECREATE_SIM_20261215_AUDIT.mdが日本語総合報告。

補修後の通常入口はcandidate/RECREATE_SIM.sh。旧L18 FAIL、旧L20 D未完了、G04既知FAIL、ENV09 BLOCKED、正式P04承認待ちは変えない。R2で認知/知覚全工程とP02本体の再運動はしていない。

P02終端gap/同じ窓のwireは既存ログから追加集計済み。一方、前回開始前の独立fingerprints.preとNTP状態のsnapshotは不足。今回の読取り結果を当時の事前採取と呼ばない。今後のP02は64指紋と時計状態を前後採取する。CPUはmonitor窓前の平均値のみ。

可搬資産の最終版はportable_r2_final/とN01_RECREATE_NATIVE_INPUTS_R2.tar.gz（sha256ファイルを照合）。N01本体の実検収は未実施。R2の再展開は過去の測定PASSをコピーしない。

patches/cumulative__*.patchが全差分。evidence/は未補修の不備再現、補修後fixture、実P01/実LLMの通常入口/STOP、build、元成果物manifest保全、回収を保存する。fixtureと実LLM、未実施とFAILを区別する。
