# L21 Native施工・検収

更新: 2026-12-15T10:53:18.930304+09:00

判定: **PASS**

原本A03_R04 P01の正常fixture、discovery timeout、before-send failure、response timeoutがexit0/21/22/23どおり。独立clientでrequest/result原文、request_id、型/QoS、Context/executor終了を検証。原本check_p01.py exit0。原本A02非運動fixture/拒否群も正常終了し、case出力と実wireを保存。

実技能dispatch0、ROSのSUCCEEDED公開0、Simulator/Controller/LLM起動0、物理Topic0。offline measured_result数値fixtureのSUCCEEDEDは非公開のbuilder試験として識別。PCAP損失/外部packet/残留0。P01.statusは現地の実検収後にのみ生成し、N02のPASSファイルをコピーしていない。

出力親directory欠落で最初のshell起動はmkdirで停止した（隔離/ROS起動前）。親を確保したp01-02とfixture-UaYwfSnSが採用証拠。ABI互換はcontract venvのjsonschemaを維持しROS用site-packages/NumPy1.26.4を明示。証拠: evidence/L21/{p01-02,fixture-UaYwfSnS,checks-02,summary}/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
