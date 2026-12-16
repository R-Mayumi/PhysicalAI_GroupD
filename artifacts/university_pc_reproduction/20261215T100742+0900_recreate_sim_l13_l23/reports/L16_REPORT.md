# L16 Native施工・検収

更新: 2026-12-15T10:53:18.929988+09:00

判定: **PASS**

第四部固有observe/CMakeLists.txt/src/configとl01 scene/meshを独立build。既設SDK b7fec60…・MuJoCo C++3.3.6・Boost1.78・GLFW3.3.6・Conda libraryを接続しldd/readelf保存。C++制御/scene/mesh/gainは変更なし。第五部7rayで代用していない。

隔離内でl01.xmlを単独起動。SDK LowState/Sport実受信・12関節/IMU有限、第四部のC++状態JSONは異なるrevisionを継続取得し鮮度0.6秒内。正入力/技能dispatch0。元の停止方式SIGTERMで回収、残留0。証拠: evidence/L16/{preflight,observe-01}/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
