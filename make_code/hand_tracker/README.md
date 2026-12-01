# Go2 手のジェスチャー追従

テスト用PCに `hand_tracker/` フォルダ全体を移し、Go2 SDK2・MediaPipe・GUI対応のOpenCV・NumPy・PyYAMLが入った仮想環境を有効にします。PyYAMLが未導入の場合は `python -m pip install PyYAML` で追加できます。

| 実行コマンド | 用途 |
| --- | --- |
| `python test/hand_detect.py` | Go2のカメラ映像にジェスチャーと手の特徴点を表示 |
| `python test/track_turn.py` | 旋回だけで `Pointing_Up` の手を追従 |
| `python main.py` | 手のサイズの表示と、旋回・前進を含む追従 |

初期設定の `stop_size: null` で `python main.py` を起動すると、映像に `palm size` が表示されます。停止の合図にしたい手の大きさを確認し、その値を `config.yaml` の `stop_size` に設定して起動し直します。映像ウィンドウで `r` を押すと追従開始・再開、Spaceで停止、`q` または Esc で終了します。

## 設定項目

| 項目 | 意味 |
| --- | --- |
| `model_path` | 学習済みモデルのパス。相対パスは設定ファイルの場所が基準。 |
| `net_if` | Go2側のネットワークインターフェース名。`null` で自動検出。 |
| `stop_size` | 追従を解除する手のサイズ。`null` で `main.py` は映像表示のみ。 |
| `max_forward_speed_mps` | 前進速度の上限（m/s）。 |
| `slowdown_start_ratio` | 減速を始める手のサイズの、`stop_size` に対する比率。 |
| `yaw_gain` | 横方向のずれを旋回速度に変換するPゲイン。 |
| `max_yaw_speed_rad_s` | 旋回速度の上限（rad/s）。 |
| `yaw_deadband` | 画面中央からの許容ずれ。`main.py` はこの範囲内で前進。 |
| `min_gesture_score` | 追従対象と判断する `Pointing_Up` の最低スコア。 |
| `confirm_seconds` | 追従開始前に同じ手を連続認識する時間（秒）。 |
| `max_frame_age_seconds` | 追従指令に使える画像・認識結果の有効時間（秒）。 |
| `max_state_age_seconds` | 移動指令に使えるGo2の運動状態の有効時間（秒）。 |

手のサイズは、画像内の正規化座標で測った手首から中指の付け根までの長さです。別の設定ファイルは `--config` で指定できます。`--stop-size` は `main.py` の `stop_size` を上書きします。ネットワーク設定は `--net-if`、環境変数 `GO2_NET_IF`、`net_if`、自動検出の順に優先されます。
