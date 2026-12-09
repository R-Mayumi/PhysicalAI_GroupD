Go2 自然言語アクション v0.4.0（2026-12-09・ローカル作業版、push未実施）

今回の追加: inspect_surroundings（周囲確認）。既存8動作に加えて9アクション。
「周り見て」「周囲環境」「周囲環境を確認して」などに対応。
Ollamaがアクション候補を選び、Pythonが形式を検査してから実行する。
対象はLiDARによる静止診断。カメラ・YOLOによる物体名認識、迂回、音声読み上げは未実装。
周囲確認は単独で指定する。動いている場合は診断失敗とする。停止要求も送らない。

必要ファイル:
- go2_voice_Yoshida.py: 音声・文字、Ollama、命令検査、既存動作制御
- go2_environment_Yoshida.py: LiDAR診断。上のファイルと同じフォルダに置く
- go2_lidar_calibration.example.json: 校正の参考値。実機に合わせて別名のJSONを作る
既存SDKはリポジトリのvendor、インストール済み環境、または--sdk-pathで指定。

命令JSON（Ollamaが返す形式）:
{"schema_version":"1.0","actions":[{"action":"inspect_surroundings","params":{}}]}
秒数やネットワーク、校正ファイルはAIの引数にしない。PC側の起動設定で指定する。

Ollamaなしで配線を確認（実機接続なし）:
python go2_voice_Yoshida.py --text "周り見て" --engine rule --mode mock

Ollamaで解釈して模擬確認（Ollamaとqwen2.5:3bが必要）:
python go2_voice_Yoshida.py --text "周り見て" --mode mock
模擬結果はnot_observed。安全な方向や障害物を捏造しない。

実機の静止診断（接続先NICは環境に合わせる）:
python go2_voice_Yoshida.py --text "周り見て" --mode real --net-if eth0 --lidar-calibration go2_lidar_calibration.json
音声なら --text "周り見て" を --voice に置き換える。Whisperと録音ライブラリが必要。
--lidar-secondsは1〜10秒、既定3秒。--lidar-calibrationは必須。
参考JSONをそのまま正しい校正値とは扱わず、既知の床・障害物と実測で照合する。
出力: environment（6方向の幾何判定・点数・受信状況等）、summary（定型日本語）。
geometry_clear=trueは、その診断条件で障害物・未観測が検出されなかった意味。
移動の許可や安全保証ではない。物体の種類は不明。頭部の高さなど全領域も保証しない。

ファイルを分ける理由:
入口、点群計算、センサー診断、実機操作は担当と変更理由が違うため。
参照ブランチはgo2_lidar.py（計算）、go2_lidar_check.py（診断）、go2_teleop.py（キー操作）に分離。
こちらは主プログラムと診断用モジュールの2つに整理。
利点: 各処理を別々に検査できる、担当間の編集衝突を減らす、再利用しやすい。
欠点: 必要なファイルをまとめて配布する必要があり、ファイル間の呼び出しを理解する必要がある。
周囲診断モジュールは動作制御をimportせず、DDS購読だけを行う。移動の既存安全条件は変更しない。

参照元: R-Mayumi/PhysicalAI_GroupD ObjectAvoidanceByLiDAR 356e8b7
go2_lidar.py と go2_lidar_check.py を移植し、go2_voice.py/go2_teleop.pyへの依存を除去。
独立したSafetyError、診断用方向一覧、日本語整形、校正JSONエラー説明を追加。
参照ブランチとmasterは未変更。
設計図との差分: 世界モデルはPythonデータクラス。ROS msg、カメラ融合、経路計画は未実装。

検証: 全59件中57件成功、2件スキップ（音声依存faster-whisper/scipy不足）。
新規10件: アクション受理、Ollama HTTP経路、混在拒否、模擬・実機診断の振り分け、
合成点群の床・障害物判定、古い点群・移動中の拒否、代替DDSでの受信から6方向出力まで等。
Ollama実モデル・マイク・Go2実機は未確認。校正値は独立検証されていない。

履歴:
v0.3.0 + Ollama修正 c250328: 標準Ollama化（未push）
v0.4.0: 周囲確認を追加（この作業、未push）
