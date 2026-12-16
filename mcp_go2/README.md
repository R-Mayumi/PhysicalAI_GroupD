## UI・呼びかけ・OpenRouterの統合版（2026-12-16）

この `feature/go2-presentation-gui` は、実機調整済み `feature/yoshida-openrouter` の `e8429d5` にUIと常駐監視を統合したものです。

- 継続利用：`python mcp_go2/robot_app.py --keyboard --mode mock`
- 状態画面： http://127.0.0.1:8765/ （qで終了）
- 実機音声：`--keyboard --mode mock` を `--voice --mode real` にし、`--speech-engine openrouter --interpreter openrouter` と実機用Python・NICを指定します。
- 「位置Aに行って」→ 登録済み位置Aへgoto.py単独で移動。Mode3は同時起動しません。
- 常駐の「ここだよ」は小型リモコンのUWB距離を利用。有効距離・監視稼働が確認できない場合は移動を拒否します。
- キーはGit対象外の `.env`。仮想環境や生成ログは共有せず、requirementsから用意します。
- 今回の統合版の実機・実発声は未検証です。

[最新の統合内容・実機起動方法](../docs/yoshida_language_actions/presentation統合と実機調整の反映_20261216.html)

---

## 状態UIと「ここだよ」の常駐監視（2026-12-16）

継続利用の入口は `python mcp_go2/robot_app.py --keyboard --mode mock` です。UIは http://127.0.0.1:8765/ 。音声は `--keyboard` の代わりに `--voice`。qで終了。従来のvoice_client.pyは1回用として残しています。

[構成・実機起動・距離条件・変更行・検証範囲](../docs/yoshida_language_actions/常駐GUIとここだよ監視_20261216.html)。小型リモコンのUWBを利用し、実機時は有効距離と監視稼働を確認できない移動を拒否します。起動中の常駐であり、OS起動時の自動起動ではありません。今回の統合版は実機未検証です。

---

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

録音前のカウントダウンと録音中の残り時間は、その場で1秒ごとに表示します。録音用Pythonの終了まで表示を溜め込むことはありません。OpenRouterを選んだ場合の表示例：

```text
Go2 音声操作
実行モード：模擬（Go2は動きません）
音声認識：OpenRouter
録音設定：開始まで 3 秒、録音 5 秒
指示解釈：OpenRouter
「録音開始」が出たら、指示を1つ話してください。
録音まであと 3 秒
録音まであと 2 秒
録音まであと 1 秒
録音開始：5秒、マイク：…
録音中：残り 5 秒
録音中：残り 4 秒
録音中：残り 3 秒
録音中：残り 2 秒
録音中：残り 1 秒
録音終了。
OpenRouterで文字起こし中…
認識した指示：前に進んで。
実行の準備をしています…
OpenRouterで指示を解釈中…
解釈した指示：前進
模擬実行中…
模擬実行が完了しました。Go2は動かしていません。
```

`--countdown 5`なら録音前に5秒待機し、`--seconds 8`なら8秒録音します。`--mode real`を選ぶと起動時に「実行モード：実機」と表示し、実機からの案内を処理中に表示します。長い処理では5秒ごとに経過時間も表示します。進行表示は標準エラー、従来の結果JSONは標準出力へ分けています。

## 実機で使う場合

```bash
.venv-mcp/bin/python mcp_go2/voice_client.py --voice --mode real \
  --speech-engine openrouter --interpreter openrouter \
  --robot-python "$PWD/.venv/bin/python" --net-if eth0
```

NICは実際の接続先へ変更。周囲確認には --lidar-calibration /absolute/path/calibration.json が必要。
--mode realの指定はAIに任せず、起動する人が決めます。
Go2に接続した、既存のROS/SDK環境を使用してください。

action経路は起動時に`CheckMode()`で運動制御系を確認します。`mcf`と識別でき、`--state-policy`が未指定の場合は、基本動作用の内蔵ルールを自動選択します。このPCの`mode=0, error_code=100`では、お座りを開始できる判定になります。姿勢変更中のコードもルールで検査し、未指定の状態表だけを理由に拒否しません。

内蔵ルールは[非公式のmcf解析資料](https://legion1581.github.io/unitree_webrtc_sdk/go2/sport/#current-motion-mode)に基づき、実機照合済みのカスタム表とは区別して`builtin_mcf`と記録します。未知の制御系・状態を自動で許可するものではありません。カスタム表を指定すればそちらを優先し、未照合のテンプレートは従来どおり拒否します。

成功したお座り・伏せなどの直後に`StopMove`で姿勢を戻さないようにしました。座位からの起立には`RiseSit`を使い、姿勢変更のAPI応答待ちは処理に合わせて5〜7秒にします。移動後・失敗・中断時は停止を要求し、SDKの非ゼロ応答、状態受信の途絶、未知の状態、累計25cmの移動制限は引き続き検査します。

`mcf`以外ではカスタム状態表が必要です。従来の`--allow-state-code`は、その経路での受信監視用の設定です。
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

Yoshidaの実機action経路は、対応する`mcf`制御系の内蔵ルール、または`--state-policy`で指定した実機照合済みカスタム表を使います。`--log-dir`で記録先を指定できます。`mcf`以外の制御系では読み取り専用の観測で番号を照合し、カスタム表を用意してください。

[変更内容と観測手順](../docs/yoshida_language_actions/状態ログと動作許可_20261216.html)

## OpenRouterへの切替（2026-12-16）

開発ブランチ：`feature/yoshida-openrouter`。従来のYoshidaブランチから分けて管理します。

音声認識と指示解釈をそれぞれOpenRouterへ切り替えられます。キーはプロジェクト直下のGit対象外の`.env`の`OPENROUTER_API_KEY`に記入します。音声・指示は外部APIへ送信され、mockでもAPI料金が発生します。

`--robot-python`で指定する録音用環境と、MCP用の`.venv-mcp`は別環境です。OpenRouterの音声認識だけを実行する録音用環境では、`mcp`・`jsonschema`は不要です。指示のSchema検査で使う`jsonschema`は、MCP側で検査するときに読み込みます。

`openai/gpt-4o-mini`への指示解釈リクエストでは、`parallel_tool_calls`を送信しません。2026-12-16のAPI確認では、この指定と`provider.require_parameters=true`の組み合わせで、対応する接続先がなくHTTP 404になりました。Tool Callingの対応条件は維持し、応答が1ツールだけであることをPythonで検査します。HTTPエラーには音声認識・指示解釈のどちらで失敗したかも表示します。

修正後、保存済みキーと生成したテスト音声「前に進んで。」を使い、OpenRouterの音声認識（`openai/whisper-1`）→指示解釈（`openai/gpt-4o-mini`）→MCPのmock実行が終了コード0で成功しました。実際のAPI通信での確認です。マイク録音と実機の動作は、この確認には含みません。

```bash
python mcp_go2/voice_client.py --voice --speech-engine openrouter --interpreter openrouter --mode mock
```

[設定・モデル・変更点・検証範囲の説明](../docs/yoshida_language_actions/OpenRouterへの切替_20261216.html)

## 目的地移動のみ実行（2026-12-16）

`goto_location("位置A")`は、`make_code/navigation/goto.py`だけを起動します。Mode 3の起動・認識待ち・監視は行わず、カメラやWebRTC音声接続も使用しません。目的地の登録確認、ログ記録、ジョブ期限・中断時の`goto.py`への終了要求は維持します。

`--robot-python`で指定したROS環境でナビゲーションを実行します。Pythonの実行パスはシンボリックリンクを保持し、仮想環境を基底Pythonへ置き換えません。旧コマンドの`--perception-python`と`--mode3-config`は互換用に受け付けますが、目的地移動では使用しないため省略できます。

アプリで設定した地図と自己位置推定をそのまま使い、Localizationの再設定は行いません。目的地名と座標は`make_code/navigation/map.json`で検査し、既存の`goto.py`でも同じファイルを読み込みます。

```bash
.venv-mcp/bin/python mcp_go2/voice_client.py \
  --voice --speech-engine openrouter --interpreter openrouter \
  --robot-python "$PWD/.venv/bin/python" \
  --device 4 --net-if eth0 --mode real
```

今回の変更は、実機に接続しない代替ナビゲーションと実際のMCP通信で、目的地移動だけの起動・成功・失敗・中断・ジョブ期限を検査し、MCP側の回帰テスト66件が成功しました。実機の移動はこの検査では送信していません。

[旧Mode 3連携の記録](../docs/yoshida_language_actions/目的地移動とMode3の連携_20261216.html)は変更前の構成です。

[OpenRouter版とWhisper＋Ollama版の比較・計測方法](../docs/yoshida_language_actions/OpenRouter版とWhisper版の比較_20261216.html)
