# L14 Native施工・検収

更新: 2026-12-15T10:53:18.929842+09:00

判定: **PASS**

既設Conda Python3.10.13/rclpy3.3.7/NumPy1.26.4、独立ROS overlay、SDK側MuJoCo Python3.17.0/NumPy2.2.6を分離。実import・共有library mapsを保存。既存prefixの変更・downgradeなし。

user/PID/net namespaceの相違、PID1、loのみ、IPv4/6外部経路なし、Domain1/LOCALHOST_ONLY1を実測。第四/六部は明示Fast DDS XMLなし、第五部は既設のfastdds-loopback.xmlを指定。原本契約19/19、各DDS条件で独立5 Topic/10件のUTF-8原文・型・Schema/意味検査成功。RELIABLE/VOLATILE、設定KEEP_LAST10。remote introspectionのhistory=UNKNOWN/depth0を10と偽らない。

EGL受動描画640x480・12actuator有限、終了後process/UDP/TCP残留0。証拠: evidence/L14/native-01/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
