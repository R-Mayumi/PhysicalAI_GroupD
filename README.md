# 日本語音声でGo2を操作する

Go2のカメラ・音声・LiDARなどを内部PCの変更なしで外部から利用する方法と実機の確認結果は、[外部プログラム利用機能の調査資料](docs/Go2_外部プログラム利用機能調査.md)にまとめています。

Whisperで音声を日本語のテキストにし、OllamaでGo2への指示に分類します。Pythonが速度と時間を決め、公式SDKのDDS通信でGo2に送信します。WebRTCのデバイスキーは使いません。

音声操作の自作コードは `go2_voice.py` の1ファイルです。以前のデモやヘルパーファイルは読み込みません。カメラ表示は別の `make_code/go2_camera.py` で実行します。

## 小型リモコンとの距離で「ここだよ」と知らせる

Go2とペアリングした小型の **Go2 Companion Remote Control** を利用者が携帯します。Go2の `rt/uwbstate` に届く `distance_est` を使い、既定では **3 m以上を観測してから5秒以上が経過し、直近5秒の欠測時間が50%以下なら、Go2本体から「ここだよ」と一度再生**します。通知時にも、直近0.5秒以内の有効な範囲外データが必要です。2 m以内に戻ると再通知できるようになります。

有効な範囲外データは受信後0.5秒間を有効時間とし、それを超えて次の有効受信までを欠測時間として数えます。短い受信途切れでは計測をリセットしません。3 m未満の有効な距離、無効な距離、非ゼロの `error_state` を受信すると判定窓をリセットします。

Go2と有線接続したPCで、プロジェクト直下から実行します。個人PCの再現環境では `.venv/bin/python` の代わりに `../envs/sdk2/bin/python` を使えます。NIC名は `ip -br -4 addr` で確認し、下の `enx...` を置き換えてください。

```bash
export GO2_NET_IF=enx...
.venv/bin/python go2_owner_call.py --check
```

最初に小型リモコンのペアリングを済ませ、Go2とリモコンを実測で約1 m、約3 m離して `distance_est` がメートル相当で変わるか確認してください。角度の生値 `orientation_est` と `yaw_est`、状態の `error_state` と `enabled_from_app` も表示します。実機で受信と距離の増減を確認していますが、距離のずれと受信途切れが残っています。[測定記録と新しい判定方式](docs/Go2_UWB呼びかけ機能_調査と実装.md)を参照してください。`--dry-run` は同じ判定で通知を端末に表示します。

Go2から再生する場合は、[下記の音声合成](#外部pcで文字列から音声を作る)を準備し、Machidaブランチと同じWebRTCドライバーを専用環境に入れます。PyAudioをソースからビルドするUbuntu環境では `portaudio19-dev` が必要です。

```bash
python3 -m venv make_code/perception/data/speaker_env
make_code/perception/data/speaker_env/bin/python -m pip install -r make_code/perception/src/owner_call_requirements.txt
```

本体のIPは `UNITREE_ROBOT_IP` または `--ip` で指定します。WebRTCに鍵が必要な機体では `UNITREE_GO2_AES_KEY` を `.env` または `make_code/perception/.env` に設定します。音声はPCで生成し、WebRTCのAudioHub拡声器経由で送ります。本体音量が0の場合だけ再生中に3へ上げ、終了時に戻します。

```bash
make_code/perception/data/speaker_env/bin/python go2_owner_call.py
make_code/perception/data/speaker_env/bin/python go2_owner_call.py --speaker pc
```

`--speaker pc` では外部PCの既定の音声出力を使います。Linuxでは `pw-play`、`paplay`、`aplay` のいずれか、WSLではPowerShell連携でも再生できます。`--check` と `--dry-run` は音声出力の準備を省略します。

`--stop-after-audio` を指定すると、有効な離隔通知でGo2の発話処理が終わった後に、Unitree SDKの `StopMove` で歩行・旋回の停止を要求します。音声再生が失敗した場合も停止を要求します。追加のソフトウェアは外部PCで実行します。

```bash
make_code/perception/data/speaker_env/bin/python go2_owner_call.py --stop-after-audio
```

停止要求への正常応答後、`rt/sportmodestate` の新しい正常なサンプルで並進速度0.03 m/s以下・旋回速度0.05 rad/s以下が0.3秒続くと、端末に結果を表示します。応答や静止を確認できない場合は、リモコンで停止するよう表示して監視を終了します。停止要求は他の操縦入力をロックしないため、試験では対象のGo2だけを有線接続し、別の自動操縦プログラムは停止してください。最初は機体が静止した状態で確認します。

`--far-m`、`--near-m`、`--hold-s` で距離と判定窓の長さを調整できます。欠測の許容割合は50%です。処理の終了は `Ctrl+C` です。

### シミュレーションでキーボードから試す

標準シミュレーターを構築済みのPCで、プロジェクト直下から実行します。

```bash
bash tools/run_owner_call_sim.sh
```

`Go2 owner-call keyboard test` ウィンドウを選び、矢印キーか `WASD` で青い飼い主を動かします。外側の3 m円を出て5秒待ち、上記の受信条件を満たすと、PCから「ここだよ」と鳴ります。内側の2 m円に戻るか `R` でリセットすると再通知を試せます。`Esc` またはウィンドウを閉じるとMuJoCoも終了します。Go2の位置はMuJoCoのオドメーターから読み、飼い主との距離は同じ隔離環境内で模擬UWBとして送ります。

### 外部PCで文字列から音声を作る

`perceptin_machida` の音声合成処理に合わせ、Open JTalkを優先し、見つからない場合は既存のeSpeak NGを選びます。Ubuntuで初回だけ準備スクリプトを実行すると、パッケージのSHA-256を照合し、辞書・音声モデル・実行ファイルを `make_code/perception/data/open_jtalk/` に展開します。 [参照実装](https://github.com/R-Mayumi/PhysicalAI_GroupD/blob/0877f3f9c3b3b2057726c8656d4f9e885aff6ae2/make_code/perception/src/go2_speaker.py)

```bash
python3 make_code/perception/src/prepare_open_jtalk.py
python3 -m make_code.perception.src.tts --text 'ここだよ。' --output /tmp/koko-dayo.wav
```

準備後のWAV生成は外部PC上でオフライン実行できます。Open JTalkでは短文（300文字以内）を渡してください。Pythonからは `make_code.perception.src.tts.save_speech(text, output)` を呼べます。`output` に `Path` を渡すとPCM WAVを保存し、音声の長さを秒で返します。

生成音声の既定の増幅は +6 dBで、ピークが -1 dBFSを超えない範囲で適用します。CLIの `--gain-db` またはPythonの `gain_db` で調整できます。`0` を指定すると合成器の元の音量を使います。

## カメラ映像を取得・表示する

Go2とPCを有線で接続し、PCのGo2側NICに `192.168.123.99/24` などGo2と通信できる未使用のIPv4アドレスを設定してください。NIC名とアドレスは `ip -br -4 addr` で確認できます。プロジェクト直下の `.env` にある `GO2_NET_IF` を利用します。指定の優先順位は `--net-if`、環境変数 `GO2_NET_IF`、プロジェクト直下の `.env`、`192.168.123.0/24` のNICの自動検出です。環境変数を空にすると `.env` を使わず自動検出します。

このPCでは既存の `.venv` を利用できます。映像配信は同梱の公式SDKとCycloneDDSを使用し、`--check` の画像復号やJPEG以外の画像形式の変換には既存のOpenCV・NumPyを使用します。

まず画像を1枚取得・復号して確認します。成功すると解像度とバイト数を表示して終了します。

```bash
cd ~/pyhai_go2_workspace
.venv/bin/python make_code/go2_camera.py --check
```

続けてブラウザへの映像配信を起動します。

```bash
.venv/bin/python make_code/go2_camera.py
```

端末に表示される `http://127.0.0.1:8080/?token=...` をこのPCのブラウザで開いてください。Go2から画像を繰り返し取得してMJPEGとして配信します。ページ内に受信状態やエラーを表示し、受信エラー時は再試行します。終了は端末で `Ctrl+C` です。ロボットの動作指令は送りません。

NICやポートを明示する例：

```bash
.venv/bin/python make_code/go2_camera.py --net-if enx9c69d351a4cf --port 8081
```

別のPCやスマートフォンからは、同じLANにつなぎ、表示URLの `127.0.0.1` を配信PCのLAN側IPに置き換えます。IPは `hostname -I` で確認してください。既定では `0.0.0.0` で待ち受け、URLのトークンが必要です。このPCだけで見る場合は `--host 127.0.0.1` を指定できます。

`Go2用のIPv4アドレスを持つNICを特定できません` と表示された場合は、有線接続・NIC名・IPv4設定を確認してください。`GetImageSample 応答コード` のエラーは、Go2の電源・接続と正しいNICを確認してください。ポートが使用中なら `--port 8081` などに変更できます。

## 初回の配置と依存関係

PCの通常の端末で実行します。

```bash
bash ~/ros_ai_workspace/pyhai_go2_workspace/setup.sh
```

`~/pyhai_go2_workspace` にアプリ、公式SDKのコピー、`.venv` を作成します。既存の `ros_ai` 環境のライブラリを共有するため、新しいパッケージのダウンロードや既存環境の変更は行いません。完全に独立した環境ではないため、`~/miniforge3/envs/ros_ai` は残してください。`requirements.txt` は直接依存、`dependencies.lock.json` は作成時のインストール済み配布パッケージのバージョン一覧です。セットアップでは一覧との一致も検査します。

Whisperの保存済み `base` モデル、Ollamaサーバーと保存済み `qwen2.5:3b` モデルは既存のものを使います。これらはPythonライブラリとは別の依存です。Ollamaは `127.0.0.1:11434` で起動している必要があります。アプリはモデルを自動ダウンロードしません。

## 接続確認

Go2に接続するPC側のネットワークインターフェース名は、このディレクトリの `.env` に保存します。これはデバイスキーではありません。

```dotenv
GO2_NET_IF=enx9c69d351a4cf
```

通常は `--net-if` を省略できます。優先順位は `--net-if`、環境変数 `GO2_NET_IF`、アプリと同じ場所の `.env`、自動検出です。`.env` はGit管理から除外し、設定例は `.env.example` に残しています。

```bash
cd ~/pyhai_go2_workspace
.venv/bin/python go2_voice.py --check
```

APIと運動状態を確認するだけです。停止を含めて動作指令を送りません。自動検出する場合は `.env` の `GO2_NET_IF` を空にし、同名の環境変数も未設定または空にしてください。PCの有線側にはGo2と通信できるIPv4アドレスが必要です。

## 音声操作

```bash
cd ~/pyhai_go2_workspace
.venv/bin/python go2_voice.py
```

Enterを押すと3秒待ってから5秒録音します。「前に進んで」「後ろに下がって」「左に曲がって」「右に曲がって」「止まって」「立ち上がって」「伏せて」のように、1回に1つの動作を話してください。`q` で停止を要求して終了します。リモコンのスティックは中立にしてください。

1回だけ録音する例：

```bash
.venv/bin/python go2_voice.py --once
```

文字で試す例。このコマンドは実際に動作を指示します。

```bash
.venv/bin/python go2_voice.py --text '前に進んで'
```

ロボットへ接続せずにOllamaの分類だけ試す例：

```bash
.venv/bin/python go2_voice.py --dry-run --text '後ろに下がって'
```

マイク一覧：

```bash
.venv/bin/python go2_voice.py --list-devices
```

マイクを指定する場合は `--device 2` のように一覧の番号を指定します。番号は接続状況によって変わります。

## 状態コード100で中断する場合

通常は状態コード0だけを許可します。コード100の意味は未確認であり、正常を示す値とは断定していません。本体とUnitree Goアプリの警告を確認したうえで、この実機の開始時のコード100を個別に許可するには、次を実行してください。

```bash
.venv/bin/python go2_voice.py --check --allow-state-code 100
.venv/bin/python go2_voice.py --allow-state-code 100
```

この指定でも、100以外の非ゼロコードは許可しません。開始時のコード（0または100）を固定し、その後に別の値へ変わった場合は、0への変化も含めて停止します。距離制限・状態の鮮度・数値の検査は引き続き有効です。`--check` は停止を含む動作指令を送信しません。実機での動作確認は必要です。

## 30cm範囲の設定

直進速度は0.15 m/s、通常は1秒です。起動中の前進・後退の指令距離の合計を25cmに制限し、30cmに対して5cmの停止余裕を残します。1回目の指令が15cmなら、2回目は残り10cmまでです。前進後に後退しても、消費した指令距離は戻しません。実際に動かなかった場合も消費します。

Go2の状態値で開始位置からの平面距離を継続監視します。25cmに達したとき、状態受信が0.5秒途切れたとき、またはロボットがエラーコードを通知したときは停止を要求し、その起動中は動作を再開しません。開始位置は自動で取り直しません。再起動すると現在位置が新しい開始位置になります。

旋回は0.2 rad/sで0.5秒です。直進距離の指令枠は消費しませんが、位置の監視は行います。音声認識・Ollamaの処理中や入力待ちにも位置と通信を監視します。終了・例外時は停止を要求します。

**これはソフトウェアによる制限です。物理的に必ず30cm以内で停止する保証はありません。** 位置推定誤差、滑り、制動距離、通信断、リモコンや別プログラムからの指令は制御しきれません。監視もGo2が返す状態に依存します。現場で実際の動きを確認し、必要な場合はリモコンから停止してください。

SDKの `Move` は応答を待たないため、送信成功だけで実際に動いたとは判定しません。指令前後の状態値による位置差を表示します。旋回や移動していない場合も、この表示から実動作を保証するものではありません。

## 初学者向けの読み方

`main` が全体の流れです。`record` が録音、`classify` がOllamaへの問い合わせ、`Robot` がGo2との通信、`SafetyGuard` が距離と状態の検査です。定数はファイルの上部にまとめています。`--help` でオプションを確認できます。

今回の環境では、実機ネットワークやマイクへアクセスできないため、新しい統合ファイルでの音声・実機動作は配置後の確認が必要です。以前のデモで確認できたSDK・モデル・音声入力方式を引き継いでいます。
