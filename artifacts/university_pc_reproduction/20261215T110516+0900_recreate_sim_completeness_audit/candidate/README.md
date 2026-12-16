# Native R2 追加監査用の作業コピー

通常入口はRECREATE_SIM.sh。旧封印rootは保全し、この新規コピーで停止/ready/HTTP error本文/総期限を修正した。固定model/Prompt/Schema/制御/閾値は不変。

- 新規source build: llama-server Vulkanと第四部専用観測器を確認。
- 実LLM: API約7.395秒、実推論中STOP、所有server/port回収を確認。
- P01: 通常入口の原本4ケース+A02 fixture18結果、SUCCEEDED0/技能0。STOP約0.48秒で130、中断を合格にしない。
- P02: 今後は入口で64指紋とNTP/時計源を前後保存。今回確認はmetadata-only。P02/認知/知覚の全工程をR2で再実行していない。
- 旧L18距離FAIL、旧L20欠測D打切り、G04既知FAIL、ENV09 BLOCKEDと正式P04承認待ちは不変。

```bash
bash RECREATE_SIM.sh status
bash RECREATE_SIM.sh verify-assets
```

LLMだけを確認するなら端末1で llm、端末2で stop。cognitive/perception/P01/P02は元の施工境界を守る。新しい運動やP04を自動再開しない。R2のP02本体/実停止と認知/知覚全体の再検収は未実施。p04-readinessはBLOCKED/42。

可搬入力は親rootのportable_r2_final/とN01_RECREATE_NATIVE_INPUTS_R2.tar.gz。N01本体のABI/GPU/性能は未検証。新rootのSOURCE_INPUT_MANIFESTは入力整合だけで、現地測定PASSを引き継がない。

実測と修正差分は親rootのevidence/、patches/、reports/REQUIREMENT_COVERAGE.md。今回追加Simulator/Controller起動・実技能dispatchは0。追加監査の詳細はworkspace docs/university_pc_reproduction/RECREATE_SIM_20261215_AUDIT.md。
