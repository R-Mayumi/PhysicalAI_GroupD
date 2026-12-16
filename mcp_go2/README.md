# Go2 音声→Ollama→MCP v0.7.0

今回の通常入口は mcp_go2/voice_client.py です。
Whisperの文字起こし→OllamaのTool Calling→Python検査→MCP→登録済みPython→実行結果まで接続。
既定はmock。1回の発話で1ツールを実行し、Pythonの終了まで同じMCP接続を維持します。
既存go2_voice_Yoshida.pyを直接起動する方法は従来のままです。

## ファイルの役割

- voice_client.py: 全体の入口・設定・結果表示
- speech_input.py: 録音／保存音声→日本語。既存のWhisper処理を別Python環境で再利用
- ollama_tools.py: MCPツール一覧をOllamaへ送り、ツール名・引数の候補を受け取る
- tool_policy.py: 公開ツール・JSON形式・数値・登録済み目的地を検査
- mcp_link.py: MCP接続・結果受信・子Pythonの終了待ち・中断
- server.py / routes.py / jobs.py: v0.6.0の窓口・対応表・実行管理を継続利用
- call_tool.py: AIなしの確認用。MCP接続部分をmcp_link.pyへ共通化
新しい主要5ファイルは、それぞれ約50〜80行です。
MCP入口はv0.7.0、動作本体はv0.5.0、make_codeはmaster 0b8f1f0のコピーです。

## 初回準備

プロジェクト直下で、Python 3.11以上のMCP用環境を作ります。

```bash
python3.12 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r mcp_go2/requirements.txt
```

音声認識には保存済みのWhisperモデル、faster-whisper、NumPy、SciPy、sounddevice等が必要。
--robot-pythonには、これらとROS/Unitree SDK等が入った既存Pythonの絶対パスを指定します。
MCP用環境とは分けて利用できます。モデルは自動ダウンロードしません。
OllamaをこのPCで起動し、ollama listで保存済みモデル名を確認してください。
既定モデルはqwen2.5:3b。別モデルは--modelで指定。Tool Calling対応が必要です。
この作業ではOllamaサーバー未起動を確認。実モデルでの推論は未確認です。

## 最初は文字で、Ollama→MCPを確認

```bash
.venv-mcp/bin/python mcp_go2/voice_client.py --text "お手"
.venv-mcp/bin/python mcp_go2/voice_client.py --text "お座り"
.venv-mcp/bin/python mcp_go2/voice_client.py --text "周り見て"
```

既定mockなので動作指令は送信しません。ただしOllamaは実際に呼びます。
従来の限定ルールへ自動で切り替えることはありません。

## 音声を含む全経路

```bash
.venv-mcp/bin/python mcp_go2/voice_client.py --voice \
  --robot-python /absolute/path/to/project/.venv/bin/python
```

カウントダウン後に「お手」など1つの指示を話します。録音は既定5秒。
--deviceでマイク、--whisper-modelで保存済みモデル名またはパスを指定できます。
--audio-file /absolute/path/command.wav なら保存音声から同じ経路を確認できます。
1回録音→実行→終了です。動作中に別の音声を聴き続ける機能は含みません。
実行中の中断はCtrl+Cで子へ停止を要求します。物理的な停止保証ではありません。

## 実機で使う場合

```bash
.venv-mcp/bin/python mcp_go2/voice_client.py --voice --mode real \
  --robot-python /absolute/path/to/project/.venv/bin/python --net-if eth0
```

NICは実際の接続先へ変更。周囲確認には --lidar-calibration /absolute/path/calibration.json が必要。
--mode realの指定はAIに任せず、起動する人が決めます。
Go2に接続した、既存のROS/SDK環境を使用してください。

2026-12-09の利用者指定により、action経路の本体状態コードは既定で0・100・1001・1002を許可します。
開始時と実行中の両方に適用し、MCPクライアントへの追加オプションは不要です。
これらの値の間で状態が変わっても継続します。1003など許可値以外は引き続き拒否します。
100・1001・1002の意味や本体の正常性を確認した変更ではありません。
SDKのAPI戻り値は0のみ成功とし、位置・通信鮮度の監視や中断後の再開禁止も継続します。
既存CLIを直接使う場合は、--allow-state-code 1001で0・100・1001のみ、100で0・100のみ、0で0のみへ制限できます。
詳細は[状態コードの説明](../docs/yoshida_language_actions/音声認識改善と状態コード100の扱い.md)を参照してください。

## 目的地名と座標

「机に行って」には make_code/navigation/map.json の登録が必要です。
形式は {"机":{"x":実際のX座標,"y":実際のY座標,"yaw":実際の向き}}。
上記は形式の説明で、そのままJSONとして使える数値入り見本ではありません。
座標は外部アプリの地図に合わせた実測値で登録します。地図とLocalizationの準備も必要です。
登録名をOllamaへ伝え、未登録の名前はMCP呼び出し前に拒否します。
目的地名→goto_location→goto.py。明示した地図座標→goto_pose→go2_goto.py。
座標を入力していない場合に、Ollamaがgoto_poseの座標を作っても拒否します。
ナビゲーションには既存音声動作の25cm制限が適用されません。元のNavigationの仕様を維持します。

## 命令が流れる例

1. Whisperが「お手」と文字起こし。
2. MCPから取得したツール一覧・SchemaをOllamaへ送る。
3. Ollamaが {"name":"action","arguments":{"name":"shake_hand"}} を候補として返す。
4. Pythonがツール名・引数・数値を検査。
5. MCPのactionを呼び、go2_voice_Yoshida.pyへJSON命令を渡す。
6. 子は再度Ollamaを呼ばず、既存の検査・SDK処理へ進む。
7. job_statusで子Pythonの終了とログを確認し、結果を表示。
結果を別のOllama推論で言い換える処理は追加せず、実行ログと定型文で返します。

## 維持した制約

- 公開済みのツールだけ。任意のファイル名・シェル・起動オプションをAIから受け付けません。
- 停止語はOllamaを待たずMCPの停止へ。否定・質問は既存の前処理で拒否。
- 1回1ツール。複数のTool Calling回答は一括拒否。動作の部分採用・自動再試行はしません。
- JSON Schemaに加え、既存の数値補完・距離/速度/時間の上限を検査。
- Ollama未接続・HTTPエラー・空/未完了/不正な回答なら動作開始前に拒否。
- 人の追従・カメラ等は既存make_codeを起動するところまで。手追従のGUIのr操作は残ります。
- 同じMCP内の子は1件。外部アプリや別サーバーとの並行指令は管理対象外。
- 子の終了コード0を実機の到達・姿勢完成・物理停止の保証とは扱いません。
- Ollamaの解釈が意味的に常に正しいことを保証する検証器ではありません。
- 音声認識は180秒、Ollama応答は既定120秒、子処理は既定150秒で待ち時間を制限。

## テストの範囲

新規14件＋既存MCP10件の計24件が成功。
代替Whisper文字起こし→実際のHTTP送受信→実際のstdio MCP→子Pythonの模擬実行を確認。
お手・お座り・周囲確認、登録名/明示座標のナビゲーション、停止優先、異常回答の拒否等を検証。
Whisperの録音/音声ファイル引き渡しと失敗処理も代替データで確認しました。
実Whisperモデル、マイク、実Ollamaモデル、ROS/Go2実機、GUIの動作確認ではありません。
以前の動作本体68件を今回再実行したという意味でもありません。

```bash
.venv-mcp/bin/python -m unittest discover -s mcp_go2 -p 'test_*.py' -v
```

ローカル作業版・未push。masterと動作本体v0.5.0は変更していません。
公式資料: https://docs.ollama.com/capabilities/tool-calling
公式MCP SDK: https://py.sdk.modelcontextprotocol.io/

## 状態ログと姿勢による動作許可（2026-12-16）

Yoshidaの実機action経路で姿勢変更・移動を行うには、確認済みの状態表が必要です。`--state-policy`と`--log-dir`をvoice_client.pyまたはserver.pyに渡せます。まず読み取り専用の観測で実機の番号を照合してください。

[変更内容と観測手順](../docs/yoshida_language_actions/状態ログと動作許可_20261216.html)

## OpenRouterへの切替（2026-12-16）

開発ブランチ：`feature/yoshida-openrouter`。従来のYoshidaブランチから分けて管理します。

音声認識と指示解釈をそれぞれOpenRouterへ切り替えられます。キーはプロジェクト直下のGit対象外の`.env`の`OPENROUTER_API_KEY`に記入します。音声・指示は外部APIへ送信され、mockでもAPI料金が発生します。

```bash
python mcp_go2/voice_client.py --voice --speech-engine openrouter --interpreter openrouter --mode mock
```

[設定・モデル・変更点・検証範囲の説明](../docs/yoshida_language_actions/OpenRouterへの切替_20261216.html)

## 目的地移動とMode 3の連携（2026-12-16）

`goto_location("位置A")`は、`perceptin_machida`の`goto.py`と`mode3.py`を1ジョブとして起動します。有効な認識を確認してから移動し、終了・中断時には両方へ終了を要求します。Mode 3は独立したMCPツールとして公開しません。

[連携の構造・準備・実行・検証範囲](../docs/yoshida_language_actions/目的地移動とMode3の連携_20261216.html)

[OpenRouter版とWhisper＋Ollama版の比較・計測方法](../docs/yoshida_language_actions/OpenRouter版とWhisper版の比較_20261216.html)
