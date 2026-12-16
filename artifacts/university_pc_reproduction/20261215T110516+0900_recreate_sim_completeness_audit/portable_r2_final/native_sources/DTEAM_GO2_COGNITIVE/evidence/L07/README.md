# Go2仮想認知行動原型 L07｜RY-N02

同じMuJoCo実験の観測を使い、固定4Bモデルによる技能提案から、独立Gate、既存0.5 m技能、実測結果、再判断までを確認する。対応する目標は固定の0.5 m前進・停止試験。D班の任意目標向け制御や実機運用の入口は含まない。

## Windows側の入口

RY-N02のPowerShellから、次のローカルフォルダーに移動して実行する。PowerShellのポリシー設定は維持する。WindowsモデルとWSLを自動で起動し、試行単位の証拠を保存する。

    Set-Location -LiteralPath "C:\Users\SPIC\Documents\ChatGPT\Project 04：Unitree Go2\L07_PROTOTYPE"
    .\PROTOTYPE_START.ps1
    .\PROTOTYPE_VERIFY.ps1
    .\PROTOTYPE_STOP.ps1 -Session 表示されたセッション名

STARTは独立1試行、VERIFYは独立3試行と別の拒否試験。STOPは別PowerShellから表示のセッション名を指定する。STARTが表示する名前が停止対象になる。起動、Action成功、目標達成、回収の結果は当該フォルダーの session_result.json とログ（今回の停止再集計は session_result.reclassified.json）から確認できる。手動のWindows推論・WSL起動・停止手順は [L06操作手順](../L06/README.md) を利用できる。

異常時の物理停止は未保証。自然発生するROS状態受信途絶の原因は未特定。単発の成功と連続技能・長時間稼働の信頼性は別評価とする。任意の自然言語制約の独立判定、およびAdmission自身が確定終了済みタスクを識別して再実行を拒否する仕組みは未対応。固定AフローはFeedback後に運動を再発行せず終了する。

[検収表](L07_ACCEPTANCE_MATRIX.md) · [報告書](L07_REPORT.md) · [構成・依存関係](PROTOTYPE_ARCHITECTURE.md) · [認知行動の証拠](COGNITIVE_LOOP_TRACE.jsonl) · [Gateの証拠](SAFETY_GATE_TRACE.jsonl) · [証拠のSHA-256](MANIFEST.sha256)

VERIFYの終了コードは固定の再現性条件、ライブ拒否試験、回収を対象とする。自然言語制約と完了済みタスクの再要求に関する受入範囲は検収表で別に判定する。
