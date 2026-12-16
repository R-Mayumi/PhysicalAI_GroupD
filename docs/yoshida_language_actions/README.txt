最新の統合版：presentation統合と実機調整の反映_20261216.html。対象は feature/go2-presentation-gui。実機調整e8429d5を反映。

最新追加（2026-12-16）：常駐GUIとここだよ監視_20261216.html。継続利用の入口は mcp_go2/robot_app.py。以下の過去版の説明は履歴として残します。

【現行版 v0.5.0】お手・お座りを追加。最新手順はREADME_v0_5_0.txtと「お手とお座りの追加_v0_5_0.html」を参照。以下は過去版の説明です。

【現行版 v0.4.0】周囲確認を追加。最新手順はREADME_v0_4_0.txtと「周囲確認の追加_v0_4_0.html」を参照。以下はv0.3.0時点の説明です。

Go2 自然言語アクション Yoshida共有版 v0.3.0
更新日：2026-12-09

Ollamaを既定で使用する更新（2026-12-09）
これまでは--engineの既定値がruleだったため、指定を省くとOllamaを呼んでいなかった。
現在は文字入力・音声入力・保存音声のいずれも、既定でローカルOllamaを使う。
使用モデルの既定はqwen2.5:3b。--modelで変更できる。
Ollamaの別プロセスを起動し、モデルを保存したPC上で実行する。
このプログラム自体はOllamaやモデルをインストール・起動・ダウンロードしない。

1. 同じPCでOllamaアプリを起動する。端末で起動する構成なら別の端末で ollama serve。
   すでに起動済みなら重ねて起動しない。
2. ollama list でモデル名を確認する。
3. qwen2.5:3bが未保存なら、必要に応じ初回に ollama pull qwen2.5:3b。
   別の保存済みモデルを使う場合は --model にその名前を指定する。
4. Go2に送信せず、まず以下でOllamaの解釈を確認する。

python go2_voice_Yoshida.py --text "10cm前に進んで" --mode plan
python go2_voice_Yoshida.py --voice --mode plan
python go2_voice_Yoshida.py --text "前に進んでから右に曲がって" --mode mock

--engine ollamaを明示しても同じ。ruleを使う場合だけ--engine ruleを付ける。
--mode mockはGo2の実行を模擬する指定であり、Ollamaを模擬する指定ではない。
AIも使わずに確認する場合：
python go2_voice_Yoshida.py --text "前に進んで" --engine rule --mode mock

正常なら端末に「指示解釈：Ollama / モデル名」と「Ollamaの回答を受信しました」が表示される。
結果JSONのprovenance.engineがollamaなら、Ollamaの応答を使って検査した計画。
停止語は従来どおりAIを待たずに処理し、engineはstop_overrideとして記録。
--input-jsonはAIを呼ばず、engineはjsonとして記録。ruleはruleとして記録。
AIの回答後にもPythonによる数値・全計画の検査を行う。SDK・停止・数値上限は変更なし。

待ち時間は既定120秒（以前20秒）。--ollama-timeout 180などで変更可能（最大600秒）。
未起動・モデル未保存・タイムアウトでは動作を拒否し、ruleへ自動で切り替えない。
文字起こしが間違っている場合はOllamaの前段の問題なので、音声ログも確認する。
最新の変更箇所と行番号は「Ollamaの利用と変更点_20261209.html」を参照する。

今回の検証：全49件中47件成功、音声用ライブラリ不足で2件スキップ。
新規13件は、代替HTTPサーバーへの実際のPOST、応答の採用、文字・音声の既定経路、
異常回答・接続失敗時の送信抑止、停止時のAI迂回などを確認。
このMacではOllamaサーバーが起動していないため、実モデル推論・実機動作は未検証。

対象プログラム：リポジトリ直下の go2_voice_Yoshida.py
音声認識の変更点・現在の工夫・状態コード100の詳しい説明：
このフォルダの「音声認識改善と状態コード100の扱い.md」を参照する。
初版の行番号付き解説：このフォルダの 開発ガイド_v0_3_0.html をブラウザで開く。
このHTMLはGitHub上ではソース表示になるため、cloneまたはダウンロード後に開く。
音声認識・状態コード判定の更新によりHTMLと現在のPythonファイルの行番号は異なる。
状態コード・指示解釈の最新の扱いは、このREADMEとPythonファイルを参照する。

変更範囲
既存のYoshida版v0.2.0に実機接続・指令送信を追加。
go2_voice.py、カメラ、ナビゲーション、SDK、setup.sh、共通requirements、
他担当のプログラム、既存READMEは変更していない。

状態
8動作の実機送信処理を実装。変更後の実Go2・実SDK通信は未検証。
「送信を実装した」と「実機で確認した」は別。
既定はplan。--mode realを明示した場合のみ実機送信する。
コピー元で動作したLinux上のSDK・DDS環境を使用する。

リポジトリ直下での実行例
pythonは動作確認済み環境のPython（例 .venv/bin/python）を使用。
eth0は実際のGo2接続用インターフェース名に置き換える。

python go2_voice_Yoshida.py --version
python go2_voice_Yoshida.py --text "前に進んでから右に曲がって" --mode plan
python go2_voice_Yoshida.py --text "前に進んでから右に曲がって" --mode mock
python go2_voice_Yoshida.py --check --net-if eth0
python go2_voice_Yoshida.py --text "前に進んでから右に曲がって" --mode real --net-if eth0
python go2_voice_Yoshida.py --voice --engine ollama --mode real --net-if eth0

音声認識の改善（2026-12-02）
対象はgo2_voice_Yoshida.py。go2_voice.pyの音声処理は変更していない。
既定の--whisper-model autoは、プロジェクト内の保存済みsmallを優先する。
保存先：physical_ai/models/faster-whisper-small
このPCにはsmallを配置済み。モデルファイルはGit管理の対象外。
プロジェクト内にない場合は保存済みキャッシュのsmall、次にbaseを探す。
モデルは起動時に自動ダウンロードしない。

候補数を1から5へ増やし、対応する日本語の操作語を認識のヒントに追加。
録音のDC成分を除去し、小さい音量を最大4倍まで補正する。
複数チャンネルで録音した場合は平均せず、音量の大きい側を使う。
入力音量が小さい場合・音割れがある場合は端末へ表示する。
聞き取れない文字を推測でアクションに置き換える処理は追加していない。
smallの認識はbaseより時間がかかる場合がある。

まず実機へ送らず、録音開始の表示後に「前に進んで」と話して確認する。
.venv/bin/python go2_voice_Yoshida.py --voice --mode plan

マイク一覧を表示し、必要なら番号または名前を指定する。
.venv/bin/python go2_voice_Yoshida.py --list-devices
.venv/bin/python go2_voice_Yoshida.py --voice --mode plan --device 3
3は一覧に出た使用したいマイクの番号に置き換える。

同じ音声で再確認する場合はWAVへ保存して読み直せる。
WAVは音量補正前の16kHzモノラル音声。
.venv/bin/python go2_voice_Yoshida.py --voice --mode plan --save-audio /tmp/go2_voice_test.wav
.venv/bin/python go2_voice_Yoshida.py --audio-file /tmp/go2_voice_test.wav --mode plan
.venv/bin/python go2_voice_Yoshida.py --audio-file /tmp/go2_voice_test.wav --mode plan --whisper-model base
--beam-size 1で候補数だけ減らすことも可能。--modelはOllama用であり音声認識モデルではない。

別PCへsmallを配置する場合（初回のみネット接続が必要）
.venv/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download("Systran/faster-whisper-small", local_dir="physical_ai/models/faster-whisper-small", allow_patterns=["config.json", "model.bin", "tokenizer.json", "vocabulary.*", "preprocessor_config.json"])'
このPCに保存したモデルのrevision：536b0662742c02347bc0e980a01041f333bce120
設定のAPI参照：https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/faster_whisper/transcribe.py

--checkは状態受信とAPI確認のみで、停止を含む動作指令は送らない。
既定の右旋回は0.1rad（約5.7度）で、90度ではない。
距離・角度は速度×時間の指令値。目標への到達を保証する位置制御ではない。

状態コード0・100・1001・1002の受け入れ（2026-12-09更新）
利用者の指定により、標準でSportModeState.error_codeの0・100・1001・1002を許可する。
開始時にいずれの値でも接続でき、実行中にこの4値の間で変化しても中断しない。
2026-12-02に0・100を許可し、2026-12-09に1001、続いて1002を追加した。
以前は標準で0のみ、--allow-state-code 100でも開始時の値に固定していた。
--allow-state-code 1002が現在の既定値。MCP経由でも追加指定なしで適用される。
--allow-state-code 1001は0・100・1001のみを許可し、1002は拒否する。
--allow-state-code 100は従来どおり0・100のみを許可し、1001は拒否する。
0のみを許可する場合は--allow-state-code 0を付ける。

.venv/bin/python go2_voice_Yoshida.py --check
.venv/bin/python go2_voice_Yoshida.py --voice --mode real
.venv/bin/python go2_voice_Yoshida.py --text "立ち上がって" --mode real
.venv/bin/python go2_voice_Yoshida.py --check --allow-state-code 0

100・1001・1002を正常状態と解釈した変更ではない。これらの具体的な意味は確認できていない。
確認した公式SDKのメッセージ定義ではerror_codeはuint32で、各値の意味の列挙はない。
100・1001・1002を許可しても、本体やUnitree Goアプリに出ている警告を解消するものではない。
1003を含む0・100・1001・1002以外の値は拒否し、実行中なら停止を要求する。一度中断した後は、
コードが許可値に戻っても自動再開しない。
通信の鮮度、位置・速度などの数値、25cmの距離枠、動作間の低速度確認は継続する。

本体の状態コードとSDKのAPI応答コードは別物。
APIが非ゼロを返した場合は、100・1001・1002であっても引き続き失敗として扱う。
公式SDKでは4201はSPORT_ERR_SERVER_OVERTIME、4202はSPORT_ERR_SERVER_NOT_INIT。
API_IDの1001はDampを呼ぶための識別番号で、状態コード1001の意味とは別。
未確認の状態コードを許可すると、本体の異常や動作できない状態を見逃す可能性がある。
具体的な不都合は、値の定義と対象本体のファームウェアを確認しないと判断できない。
公式SDKの定義：
https://github.com/unitreerobotics/unitree_sdk2_python/blob/master/unitree_sdk2py/idl/unitree_go/msg/dds_/_SportModeState_.py
https://github.com/unitreerobotics/unitree_sdk2_python/blob/master/unitree_sdk2py/go2/sport/sport_api.py

このリポジトリに追加したテスト
python -m unittest discover -s tests_yoshida -p 'test_*.py' -v

2026-12-02時点で36件。既存16件の送信引数・動作間停止・異常・中断・CLIなどの検査に加え、
音声入力11件（無音・無効値、音量補正、逆相ステレオ、WAV再入力、
モデル選択、聞き取れない場合の実機送信抑止など）、
状態コード9件（0・100の往復、他コードでの中断、API応答との区別など）を追加。
実SDKを通す通信試験ではない。マイク・Ollama実モデル・実機を必要としない。
音声入力の検査にはnumpy、scipy、faster-whisperを含む既存.venvを使用する。
保存済みsmallモデルの読み込みと、ノイズだけの音声を拒否する処理も確認済み。
利用者から、改善後の音声認識がうまくいったとの報告あり。
設定ごとの効果や認識率の定量評価は未実施。
v0.3.0導入時には、別途、作成元の数値・命令解釈などの回帰25件も実施し、
当時の追加16件と合わせて計41件成功。
回帰25件のテストファイル自体は、この追加分には含めていない。
旧ファイルと新ファイルで引数が異なるため、既存の共通READMEのgo2_voice.py用
コマンドを、そのままYoshida版へ読み替えず、この手順を使用する。

変更履歴
v0.2.0：命令解釈・数値検査・模擬記録のみ。実機送信なし。
v0.3.0：SDK接続・状態受信・送信・監視を追加。
2026-12-02：音声認識の改善と、状態コード0・100の標準受け入れを追加。
2026-12-09：Ollamaを既定化し、呼出経路の表示・待ち時間指定・異常時の案内を追加。
各動作後に停止を要求し、低速度が継続することを確認してから次へ進む。
停止確認できない場合は後続を中止。通信断時の停止到達は保証できない。
元の分割版や別プロジェクトのGit履歴は、このリポジトリにはコピーしていない。
