# P01 検収表｜RY-N02

| Gate | 判定 | 実測・証拠 |
|---|---|---|
| P01-G01 | PASS | 第三部Rev1.1、第四部Rev0.2、原本Schema、過去証拠およびL06固定構成のハッシュが一致。[原本照合](raw/asset_integrity.log) |
| P01-G02 | PASS | 同一MuJoCoセッションの7方向rangefinderを取得。Bで正面、Cで中央非交差と側方反射を観測。[観測ログ](SENSOR_OBSERVATION_TRACE.jsonl) |
| P01-G03 | PASS | World StateとPlannerはセンサー観測と校正を使用。箱の位置・半寸法は独立評価だけが読み、B/Cの距離とodom表面点を照合。[評価結果](raw/verified_results.json) · [Interface](PERCEPTION_INTERFACE.md) |
| P01-G04 | PASS | 正式原本によるDetectionResultの両端検証を実施。HIT 5件のみ。同じ原本でWorldStateも検証。[送受信検証](DETECTION_TRACE.jsonl) |
| P01-G05 | PASS | 独立したROS Publisher／Subscriberが /groupd/detection で5件を送受信し、字句・SHA-256が一致。[送受信検証](DETECTION_TRACE.jsonl) · [DDS発見](raw/runs/ryn02-scan01-verified/topic_graph.json) |
| P01-G06 | PASS | 4観測すべてを最新World Stateへ反映。0.6秒超の旧観測は無効化し、観測点を消去した。[更新ログ](WORLD_STATE_UPDATE_TRACE.jsonl) |
| P01-G07 | PASS | 4場面のセンサー由来World Stateを既存L06 InterfaceでQwen3.5-4Bに渡した。行動選択の妥当性は報告書に別記。[入力・実応答](WORLD_STATE_UPDATE_TRACE.jsonl) |
| P01-G08 | PASS | Aは有効な非交差、Cは中央非交差と側方反射が併存、Dは注入欠測。回廊全体は全ケース判定不能。[観測ログ](SENSOR_OBSERVATION_TRACE.jsonl) |
| P01-G09 | PASS | 専用名前空間のlo・Domain 1。RTPS採取、外部通信なし。ROSの運動経路を接続せず、プロセス・UDP・Windows推論口を回収。[隔離・回収](raw/cleanup_summary.log) |
