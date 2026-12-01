# Go2 手のジェスチャー追従

## システム構成図

```mermaid
flowchart LR
    Camera["Go2 内蔵カメラ"] -->|"映像"| Capture["画像取得・復号<br/>test/hand_detect.py"]
    Capture --> Recognizer["MediaPipe<br/>ジェスチャー・スコア・21特徴点"]
    Model["test/gesture_recognizer.task"] --> Recognizer
    Recognizer --> Track["対象の選択・追従<br/>test/track_turn.py"]
    Track -->|"手の中心・見かけの大きさ"| Control["旋回・前進速度の決定<br/>main.py"]
    Config["config.yaml"] --> Settings["設定の読み込み<br/>test/settings.py"]
    Settings --> Track
    Settings --> Control
    Recognizer -->|"認識結果"| Display["OpenCV 表示・キー入力"]
    Control -->|"追従状態・速度"| Display
    Display -->|"開始・停止"| Control
    Control -->|"旋回・前進・停止指令"| Drive["SDK 指令送信<br/>MotionDrive"]
    Drive --> Go2["Go2 駆動部"]
    Go2 -->|"運動状態"| Drive
```

`test/hand_detect.py` 単体では認識結果を表示し、`test/track_turn.py` 単体では旋回のみで追従します。

## ロボットの状態遷移図

`main.py` による追従時の状態を示します。

```mermaid
stateDiagram-v2
    state Startup <<choice>>
    state "映像・サイズ表示" as Preview
    state "停止・開始待ち" as Stopped
    Active: 追従有効
    state "終了" as Closed

    [*] --> Startup
    Startup --> Preview: stop_size が未設定
    Startup --> Stopped: stop_size を設定済み
    Stopped --> Active: r を押す
    Active --> Stopped: Space または手がサイズ閾値に到達

    state Active {
        state "対象待ち・速度ゼロ" as Waiting
        state "旋回" as Turning
        state "前進" as Forward

        [*] --> Waiting
        Waiting --> Turning: 同じ Pointing_Up を規定時間確認・中央範囲外
        Waiting --> Forward: 同じ Pointing_Up を規定時間確認・中央範囲内
        Turning --> Forward: 手が中央範囲に入る
        Forward --> Turning: 手が中央範囲から外れる
        Turning --> Waiting: 対象消失・照合不成立・画像が古い
        Forward --> Waiting: 対象消失・照合不成立・画像が古い
    }

    Preview --> Closed: 終了操作
    Stopped --> Closed: 終了操作
    Active --> Closed: 終了操作・移動制御エラー
    Closed --> [*]
```

前進中は、手が大きく映るにつれて減速します。対象待ちに戻った場合は、手を再認識すると操作なしで追従を再開します。
