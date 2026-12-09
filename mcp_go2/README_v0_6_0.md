# Go2 MCP入口 v0.6.0

AI → MCP → 登録済みPython → Go2、という構成です。動作本体v0.5.0とmasterのmake_codeは書き換えません。今回の追加は呼び出す窓口です。MCP標準入出力（stdio）で接続します。

## 6つのツール

| ツール | 引数例 | 呼び出し先 |
|---|---|---|
| action | `{"name":"shake_hand"}` | go2_voice_Yoshida.py |
| goto_location | `{"location":"desk"}` | make_code/navigation/goto.py |
| goto_pose | `{"x":1.0,"y":2.0,"yaw":0.0}` | make_code/navigation/go2_goto.py |
| start_feature | `{"name":"hand_follow"}` | 対応表に登録したmake_codeのPython |
| job_status | `{"job_id":"開始時に返るID"}` | 実行中の状態・終了コード・直近ログ |
| stop | `{}` | 実行中なら中断要求、なければ既存の停止アクション |

actionのnameはforward/backward/left/right/stop/stand/sit/wait/inspect_surroundings/shake_hand/sit_downの11個。sitは従来互換の「伏せ」、sit_downは「お座り」。数値はparamsへ渡します。
例: `{"name":"forward","params":{"distance_m":0.1,"duration_s":1.0}}`
数値補完・速度や距離の上限検査は既存CLIが接続より前に実施。MCPからは--input-jsonで渡すので、子プログラムが再度Ollamaを呼ぶことはありません。

start_featureのname: camera_view / camera_check / hand_detect / hand_turn / hand_follow / pose_check。
呼び出し先がない機能は開始前に拒否します。hand_followは元のGUIのrで開始し、stop_sizeがnullなら表示のみです。MCPにしただけでキーボード操作を自動化するものではありません。

## ファイル分担（窓口を短く保つ）

- server.py: MCPのツール定義・起動設定（105行）
- routes.py: actionとPythonファイル・引数の対応（87行）
- jobs.py: 子プロセスの起動・状態・中断（89行）
- mock_action.py: 実機を起動しない呼び出し確認（7行）
- call_tool.py: AIなしでMCP通信を試すクライアント（48行）
- test_mcp.py: 実機を使わない自動テスト

## Macで模擬確認

MCP用Pythonは3.11以上。Go2側の既存Pythonとは別に作ります。プロジェクトのルートで実行:

```bash
python3.12 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r mcp_go2/requirements.txt
.venv-mcp/bin/python mcp_go2/call_tool.py list
.venv-mcp/bin/python mcp_go2/call_tool.py action '{"name":"shake_hand"}'
.venv-mcp/bin/python mcp_go2/call_tool.py goto_location '{"location":"desk"}'
.venv-mcp/bin/python mcp_go2/call_tool.py goto_pose '{"x":-1.0,"y":2.0,"yaw":0.0}'
```

既定はmock。既存actionは本物のv0.5.0 CLIの模擬モードで実行します。navigationとstart_featureは、予定ファイル・引数をmock_action.pyで表示するだけです。ROS・実機の移動・認識・地図の正しさを検証した意味ではありません。
call_tool.pyは同じMCP接続を保って終了まで待ちます。終了するとサーバーも閉じます。別の起動では前のjob_idを使えません。

## AI側のMCP設定例

example_mcp_config.jsonのcommandとargsを、このPC上の絶対パスに置き換えます。これは一般的なmcpServers形式の見本であり、AIアプリへの設定はまだ変更していません。
MCPクライアントがserver.pyを起動し、ツール一覧をAIへ渡します。AIは開始後のjob_idを保持し、job_statusで終了・ログを確認します。

## 実機用PCで使う時

MCP自体はMCP用Pythonで起動し、実機用プログラムは--robot-pythonで指定した、ROS・SDK・MediaPipe等が入った既存Pythonで動かします。既存環境へMCPを入れる必要はありません。

```bash
.venv-mcp/bin/python mcp_go2/server.py --mode real \
  --project-root /absolute/path/to/PhysicalAI_GroupD \
  --robot-python /absolute/path/to/PhysicalAI_GroupD/.venv/bin/python \
  --net-if eth0
```

これはstdioサーバーの起動例。AI側の起動設定のargsへ同じオプションを設定します。端末で起動しただけでは声を解釈しません。LiDAR診断は--lidar-calibrationに実機で検証したJSONを追加します。
実機用プログラムはLinux・既存ライブラリを前提とするものがあります。窓口をMacで動かしても、そのままGo2の実機環境になるわけではありません。

## 今回、仕様として区別したところ

1. MCPはAIモデルではなく機能の窓口です。今回はMCPサーバーと呼び出しクライアントまで。既存のWhisper→OllamaをMCPのツール選択へ自動接続する処理は追加していません。
2. goto_locationは名前、goto_poseは地図座標です。goto.pyにはmap.jsonの実座標登録が必要。地図・Localizationは外部アプリで準備します。座標をAIに推測させない運用にしてください。
3. ナビゲーションは元の処理を呼び、既存音声動作の25cm制限は適用されません。目的地制限・地図の版・対象領域は今後の別要件です。
4. 手の追従は元のGUI付きプログラムを起動するところまで。音声だけで追従開始・終了するには元の入口を別途整備します。状態コード0のみ許可という元の条件も変更しません。
5. 同じMCPサーバー内で動く子は1件だけ。外部アプリ・別サーバーからの並行指令までは排他制御できません。
6. stopはまず子へSIGINTを送り、既存のfinallyの停止処理へ渡します。強制killはしません。応答が止まった子を、物理的に停止済みとは判定しません。終了確認できるまで次の子を開始しません。
7. 既定150秒（--job-timeoutで1〜600秒）の期限で中断要求。MCP切断でも中断要求します。電源断・強制終了・通信断時の停止は保証できません。
8. exitedはPythonの終了、exit_code=0はプログラムが正常終了した意味。到達・姿勢完成・物理停止の判定は各プログラムの結果と実機で確認します。

## 検証

```bash
.venv-mcp/bin/python -m unittest discover -s mcp_go2 -p 'test_mcp.py' -v
```

新規10件成功。実際のstdio MCP通信で6ツールの一覧取得、actionの子CLI、goto.py/go2_goto.pyへの引数の受け渡し、引数拒否を確認。子プロセスの排他・中断・期限も確認しました。real経路の自動テストはテスト用Pythonを呼ぶもので、ROS・Go2は使っていません。実機・AIモデル・GUI・カメラの確認は未実施です。旧68件を今回再実行したという意味ではありません。

同梱用のmake_codeはmaster 0b8f1f0のコピーです。参照元のmaster・他担当のプログラムは変更していません。ローカル作業版・未push。

公式参考: https://py.sdk.modelcontextprotocol.io/ （MCP Python SDK 2.3.0を使用）
