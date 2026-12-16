# L13〜L23 施工40項目の照合

原本手順を1項目ずつ対応。過去に採取していない事前情報を後付けの実測にしない。

| 要件 | 監査結果 | 証拠と限界 |
|---|---|---|
| L13.1 | 既存実測・照合済 | 既設第三部/旧B venv実パスを確認。第三部は再buildしない。 |
| L13.2 | 既存実測・照合済 | 3 ZIP/CRC/安全性、151原本、133採用元、公開6文書の照合。 |
| L13.3 | 既存実測・照合済 | CPU/RAM/ABI台帳とVulkan/GPU照会を対応。N02 binary SHAを現地期待値にしない。 |
| L13.4 | 既存実測・照合済 | 新ΔX基準で旧2試行を再評価、旧判定保全、再運動なし、ENV09維持。 |
| L14.1 | 既存実測・照合済 | ROS/SDKのPython・NumPy分離を実import/mapsで確認。 |
| L14.2 | 既存実測・照合済 | user/PID/net分離、lo/外部routeなし。第4/6部XML解除、第5部XML指定。 |
| L14.3 | 既存実測・照合済 | 契約19/19、2設定各5Topic10件。設定KEEP_LAST10とremote未知/depth0を区別。 |
| L14.4 | 既存実測・照合済 | EGL描画、process/socket回収。host推論との境界はshared mailbox。 |
| L15.1 | 既存実測・照合済 | 固定rev/bytes/SHA一致、R2では正規GGUFのlink再利用。 |
| L15.2 | 追加確認済 | R2の新rootでもNative Vulkan実行体をsourceから再build。Windows同一性の主張なし。 |
| L15.3 | 既存実測・照合済 | host127.0.0.1、固定CLI/profile、GPU33/33layer、ctx4096/thread5。 |
| L15.4 | 不足発見→補修済 | HTTP異常本文欠落と総期限を追加修正・実測。実LLM7.395秒、実HTTP80.0016秒timeout。 |
| L16.1 | 追加確認済 | R2の新rootで原本観測C++のconfigure/build/ldd成功。 |
| L16.2 | 既存実測・照合済 | 第四部固有scene/mesh原本一致。今回監査ではSimulator起動なし。 |
| L16.3 | 既存実測・照合済 | 既存L16の有限/新鮮観測・実SDK受信・dispatch0/回収を参照。 |
| L17.1 | 不足発見→補修済 | 通常入口は前回読取り操作だけ。今回P01と実LLMの入口/STOPを実測。P02 STOPはmarker fixtureまで。 |
| L17.2 | 不足発見→補修済 | 終了済みready誤選択、HTTP異常本文欠落、総期限未設定を修正。重複/80秒/分割応答も実HTTP fixture。 |
| L17.3 | 既存実測・照合済 | 拒否6/binding3、実LLM拒否、production admission12fixture。既知G04 FAILを維持。 |
| L18.1 | 既存実測・照合済 | 事前plan/freeze、隔離/立位/鮮度/拒否は旧rootの現地証拠で確認。 |
| L18.2 | 停止規則により中止 | 初回FAIL後trial2/3中止、2/3未達。漏れではなく停止規則による未実施。 |
| L18.3 | 既知FAIL維持 | ΔX0.499826mでFAIL。停止/立位/他閾値成立。閾値/技能変更や再試行なし。 |
| L18.4 | 既存実測・照合済 | N02 PARTIAL/G04 FAILと現地結果を分離。拒否trial dispatch0。 |
| L19.1 | 既存実測・照合済 | 専用PythonとROS ABIを分離、第五部はMuJoCo Python3.17。 |
| L19.2 | 既存実測・照合済 | 既存1rayと専用7rayを区別。4場面/4画像/生値、原本XML保全。 |
| L19.3 | 既存実測・照合済 | 独立ROS5件/契約、4更新4失効、欠測。Guide/技能0。 |
| L20.1 | 既存実測・照合済 | 第五部依存SHAと採用planner/元worker一致。文書commit差と実装差を区別。 |
| L20.2 | 連携済・D応答FAIL | 4場面実LLM/TTL/欠測を記録。D finish=length、原本evaluator exit0と応答FAILを分離。 |
| L20.3 | 既存実測・照合済 | A-Cの前進提案もraw保全、補正/dispatchなし。 |
| L21.1 | 既存実測・照合済 | 契約/binding/auth/busy/duplicatesを保全。R2のAction差分は取消markerだけ。 |
| L21.2 | 追加確認済 | 通常入口から原本P01全4ケースとSTOP中断130を確認。中断を合格数に含めない。 |
| L21.3 | 追加確認済 | 通常入口A02 fixture実18結果、SUCCEEDED0/実技能0/物理Topic0/Simulator0。 |
| L22.1 | 過去の事前記録不足 | 専用fingerprints.preと同期状態の事前snapshotは不足。事前native freeze/L13 baselineは存在。R2は今後64指紋pre/afterを採取。 |
| L22.2 | 既存実測・照合済 | 同一P02の5.172秒立位、XY/Z/回廊/鮮度/要求0/dispatch0/正常回収は実測PASS。R2で再走行なし。 |
| L22.3 | 追加集計・測定制限あり | 同じ6.237秒窓のLowState/LowCmdと終端tail3.943msを追加集計。CPUは同試行の窓前平均値のみ。 |
| L22.4 | 既存実測・照合済 | 元P02異常なし。閾値/時刻同期変更なし。監査はmetadata/通信試験だけ。 |
| L23.1 | 承認待ち | Roy承認なしP04 BLOCKED。今回監査や非運動PASSは承認ではない。 |
| L23.2 | 意図した未実施 | 正式T01-T03は未実施。承認後の正式freeze/path整合も未完。 |
| L23.3 | 意図した未実施 | 第六部正式の物理判定は未実施。第四部の停止観測で代替しない。 |
| L23.4 | 基準機結果保全・正式未実施 | N02 T01 PASS/T02 FAIL/T03 BLOCKED、PARTIAL_VALIDATED/A03 FAILを保全。正式検収は承認後。 |
| L23.5 | 不足発見→引渡し補修 | 前回の引渡しPASSは入口検証不足だった。R2可搬資産/通常入口/追加証拠を整備。N01本体の検収は未実施。 |

各行の原文・証拠パスはREQUIREMENT_COVERAGE.json。共通規則は原本保全/独立コピー、試行選別なし、外部経路/実機/外部推論/サービス変更/Git pushなし、owned回収を横断照合。
