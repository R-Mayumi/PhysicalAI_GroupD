# SCAN_01 Perception参照Interface

## センサーと観測

L01で取得した仮想Cameraと単一rangefinder、L02の単一稼働セッション観測を調査した。P01はGo2／sceneの独立コピーに、機体base_linkの原点基準で位置 (0.285, 0, 0.12) m、水平偏角 −45、−30、−15、0、15、30、45度の7つのMuJoCo siteを定義した。公式rangefinderは各siteの+Z方向を測る。既存L01の中央rayは位置 (0.32, 0, 0.04) mで+X方向。P01中央rayは同方向のSCAN_01専用siteで測る。現行実測は既存Python環境のMuJoCo 3.17.0。L02 C++ Simulatorのバイナリと制御器は変更せず、第四部の固定Planner Interfaceを読取り参照する。 [MuJoCo rangefinder仕様](https://mujoco.readthedocs.io/en/3.3.6/XMLreference.html#sensor-rangefinder)

距離単位はm。SCAN_01の採用範囲は0.02〜1.50 m。エンジンの−1をNO_HIT、採用範囲内の有限実観測をHIT、欠測・不正・採用範囲外の返値をUNKNOWNとする。これは連続面を覆う測域センサーではなく、離散水平ray群。視野外、ray間、遮蔽の裏側、形状、中心、種類、回廊全体には不確実性が残る。Cameraは画像による証拠保存用。距離入力と画像は同じMjDataの同じ静止設定から取得する。機体状態はbase_linkの取付座標（xbody）に追加したネイティブのframepos、framequat、framelinvel、frameangvelを使用する。障害物の真値は独立評価用ファイルに限定する。

## ROSと契約

| 項目 | 仕様 |
|---|---|
| Topic／型 | /groupd/detection、std_msgs/msg/String にUTF-8 JSON |
| QoS | RELIABLE、VOLATILE、KEEP_LAST 10。両端で指定し、発見情報で型と対応端点を確認 |
| Schema | 第三部共通契約原本 DetectionResult、Draft 2020-12。全必須10項目を検証し、追加プロパティ禁止 |
| 時刻と座標 | timestamp_ns、clock=system、frame_id=base_link。スタンプは取得時。位置は校正済みrayの始点と距離から計算した表面点 |
| 出力の意味 | source=SCAN_01/mujoco_rangefinder、label=range_return。confidence=1.0は無雑音の有効返値という参照実装上の値。bbox_px=null。物体クラスの信頼度や物体中心には使用しない |
| 未検出・欠測 | NO_HITとUNKNOWNのDetectionResultは発行しない。スキャンの範囲、観測有効性、revision、期待するHIT数は別の内部coverageで管理 |

実際のPublisherはJSON Schemaを検証してから発行し、独立Subscriberも同じ原本で検証した上で情報源、base_link、system時計、0.6秒鮮度、有効性、重複時刻を照合する。受信した点だけを同一セッションの機体姿勢でodomへ変換する。原本のWorldStateを検証し、最新スキャンで置換する。0.6秒を過ぎたWorld Stateから点を消し、valid=falseにする。空のTopicを待つだけでは観測完了と判断しない。

実際の送受信ペイロードは DETECTION_TRACE.jsonl にある。Perceptionの入力例は SENSOR_OBSERVATION_TRACE.jsonl、World StateとL05-Bの入力例は WORLD_STATE_UPDATE_TRACE.jsonl を参照する。 [ROS 2 Humble QoS](https://github.com/ros2/ros2_documentation/blob/humble/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst) · [std_msgs/String 原定義](https://github.com/ros2/common_interfaces/blob/humble/std_msgs/msg/String.msg)

## 契約改訂候補

スキャン／被覆情報を伝えるエンベロープがないため、現行参照は限定した内部ファイルで age、session、revision、観測完了、ray単位の方向・距離・状態、外部校正を保持する。将来は別の観測契約または既存契約の版上げを班で合意する。式・単位・時刻の扱いとNO_HIT／UNKNOWNの相互運用を担当ノード間で試験する。今回の送受信は単発4場面で、第四部Rev0.2に記載された継続発行頻度の検収は未実施。Schemaと担当分担は変更していない。

必須項目は schema_version、timestamp_ns、clock、frame_id、source、label、confidence、valid、bbox_px、position_m。schema_version は1.0、clock はsystem、confidence は0〜1で、bbox_px／position_m はnull許容。SCAN_01が観測した有効なHITには3座標のposition_mを付ける。

世界座標変換ではsiteの取り付けを定義したbase_linkの通常座標を使う。MuJoCoのbody慣性フレームは別座標である。センサー測距点をbase_linkの観測姿勢でodomへ変換し、独立評価ではsite始点・方向と箱表面の交点を直接計算して比較する。 [MuJoCo frameposとxbody](https://mujoco.readthedocs.io/en/3.3.6/XMLreference.html#sensor-framepos)
