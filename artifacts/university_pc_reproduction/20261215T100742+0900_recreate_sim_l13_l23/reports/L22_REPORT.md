# L22 Native施工・検収

更新: 2026-12-15T10:53:18.930355+09:00

判定: **PASS**

原本run_trial.sh p02-01 debug→supervisor prepareを現地構成で実行。事前に現地P01実測からP01.statusを生成し、NATIVE_IMPLEMENTATION_FREEZE.sha256でsrc/監督/環境入口を凍結。原本check_p02.py、check_times.py runはexit0。

初期固定立位5.17201962秒/5173sample、XYdrift0.000679344m、Zrange0.000250608m、最大水平速度0.000202421m/s、状態gap0.002531607秒。計算回廊の最小離隔0.010179635m。正入力0、要求/dispatch0、物理executorはprepare/discoveryだけ。有限12関節・odometer/IMU・readiness鮮度を実測。

monitor時計168sample、wall逆行0、mono非正増分0、最大相対step2.004μs、最大readiness age1.329ms、PCAP逆行0/79647packet・損失0。保存PCAPのSEDP endpoint GUID/型/TopicとDATA writer sequenceを照合しLowState24763件/LowCmd26640件、最大DATA間隔3.255ms/2.602msを識別。一意RTPS sequence数であり、application deserialize件数と混同しない。停止順はacceptance終了→adapter→monitor→recorder cooperative flush→controller launch INT clean→Simulator TERM143→capture exit0。forced0、process/UDP残留0。時刻同期・サービス・管理設定は不変。

証拠: evidence/L22/debug/p02-01-2bcf758d/、preflight/の原本検収stdout、L22_METRICS.json。P02 PASSはP04承認ではない。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
