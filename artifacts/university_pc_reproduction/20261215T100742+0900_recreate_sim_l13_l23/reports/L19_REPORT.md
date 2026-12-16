# L19 Native施工・検収

更新: 2026-12-15T10:53:18.930179+09:00

判定: **PASS**

原本MuJoCo Python3.17.0の同一MjDataから生成した7専用rangefinderを使用。既存l01_front_range1本と区別。A=全ray非交差、B=中央と±15度反射、C=中央非交差/30・45度反射、D=欠測UNKNOWN7件。4画像と生sensordata、独立AABB交点比較を保存。入力XML/meshとsimulator.pyの計算不変、scan XML生成は作業コピーのみ。

独立ROS送受信5件のwire SHA一致、原本DetectionResult Schema/意味検査。World State更新4回と0.6秒失効4回。Guide/走行/LLMなし、正入力/dispatch0、namespace/PCAP損失/残留0。ray非交差は移動回廊の安全保証ではない。証拠: evidence/L19/scan-01/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
