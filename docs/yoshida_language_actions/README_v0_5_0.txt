Go2 自然言語アクション v0.5.0 / 2026-12-09 / ローカル作業版・push未実施

追加: お手=shake_hand→SportClient.Hello() / API 1016
追加: お座り=sit_down→SportClient.Sit() / API 1009
伏せる=sit→SportClient.StandDown() / API 1005 は従来どおり。
旧版のaction ID sitは伏せる意味を維持（既存JSON互換）。「座って」は今回からsit_down。

命令例（Ollamaの回答形式。schema_version 1.0は維持）:
{"schema_version":"1.0","actions":[{"action":"shake_hand","params":{}}]}
{"schema_version":"1.0","actions":[{"action":"sit_down","params":{}}]}
お手・お座りは引数なし、単独で指定する。
お手の左右指定、おかわり、回数指定、他の動作との連続実行は未対応。

必要ファイル:
- go2_voice_Yoshida.py: 入口、Whisper、Ollama、検査、SDK呼出し
- go2_environment_Yoshida.py: 周囲確認用。同じフォルダに配置
- 周囲確認を実機で使う場合だけ、実機に合わせた校正JSONが必要
既存SDKは環境にインストール、リポジトリ直下のvendor、または--sdk-pathで指定。
SDK・センサーコードそのもの、master、参照ブランチは変更していない。

Ollamaなしで模擬確認:
python go2_voice_Yoshida.py --text "お手" --engine rule --mode mock
python go2_voice_Yoshida.py --text "お座り" --engine rule --mode mock

Ollamaの解釈を使う模擬確認（Ollama起動とqwen2.5:3bが必要）:
python go2_voice_Yoshida.py --text "お手" --mode mock

実機で送信する場合（NIC名は実際の接続先に置き換える）:
python go2_voice_Yoshida.py --text "お手" --mode real --net-if eth0
python go2_voice_Yoshida.py --text "お座り" --mode real --net-if eth0
音声なら --text "お手" を --voice に置き換え、録音時に「お手」と話す。

実機処理:
命令全体を検査→接続→状態検査→停止要求・低速度確認→HelloまたはSitを1回送信→
固定5秒の状態監視→停止要求・低速度確認→終了。
5秒は暫定の監視時間であり、メーカー保証の動作時間ではない。
Helloはメーカー既定のジェスチャーを呼ぶ。前脚・関節軌道は自作しない。
機体・ファームウェアの対応や実際の動作、監視時間との適合はGo2での確認が必要。
SDKにメソッドがない、API応答が非ゼロ、状態が古い・異常等の場合はエラーにする。
新しいSit/Helloにも既存の状態コード・位置上限の監視を適用。
API受理と姿勢完成は別。成功結果でもgesture_completion_verified=false。
完了状態はsdk_gesture_request_accepted。姿勢の完成や脚の接触は確認していない。

周囲確認（v0.4.0の機能を維持）:
python go2_voice_Yoshida.py --text "周り見て" --engine rule --mode mock
python go2_voice_Yoshida.py --text "周り見て" --mode real --net-if eth0 --lidar-calibration go2_lidar_calibration.json
--lidar-secondsは1〜10秒、既定3秒。校正JSONは必須。参考値は実機に合わせて検証する。
物体名の分類・自動迂回・音声読み上げは未実装。結果は移動許可ではない。

テスト:
python -m unittest discover -s tests_yoshida -p 'test_*.py' -v
全68件中66件成功、2件スキップ（faster-whisper/scipy不足）。今回9件追加。
追加項目: 言い方、伏せとの区別、混在・引数拒否、SDKメソッド対応、
APIエラー、異常後の送信拒否、受信断、メソッド未対応、結果表示、Ollama HTTP接続。
Go2実機・Ollama実モデル・マイクの実動作確認はしていない。

ファイル分割:
主プログラムとLiDAR診断は変更理由・必要なライブラリが違うため2ファイルに分ける。
台帳・プロンプト・SDKの対応は主プログラムにまとめ、確認箇所を追いやすくする。
ファイル分割は実行順序の分割ではない。mainから必要な処理を呼び出す。

履歴（いずれも今回のローカル作業）:
c250328: v0.3.0の標準エンジンをOllamaへ変更
 d5db4c6: v0.4.0 周囲確認
v0.5.0: お手・お座り追加。この版も未push。
参照SDK: vendor/unitree_sdk2_python/unitree_sdk2py/go2/sport/sport_client.py
Sitは142行目〜、Helloは164行目〜。sport_api.pyのIDは1009と1016。
公式: https://github.com/unitreerobotics/unitree_sdk2_python/blob/master/unitree_sdk2py/go2/sport/sport_client.py
