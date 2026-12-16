## UI・呼びかけ・OpenRouterの統合版（2026-12-16）

この `feature/go2-presentation-gui` は、実機調整済み `feature/yoshida-openrouter` の `e8429d5` にUIと常駐監視を統合したものです。

- 継続利用：`python mcp_go2/robot_app.py --keyboard --mode mock`
- 状態画面： http://127.0.0.1:8765/ （qで終了）
- 実機音声：`--keyboard --mode mock` を `--voice --mode real` にし、`--speech-engine openrouter --interpreter openrouter` と実機用Python・NICを指定します。
- 「位置Aに行って」→ 登録済み位置Aへgoto.py単独で移動。Mode3は同時起動しません。
- 常駐の「ここだよ」は小型リモコンのUWB距離を利用。有効距離・監視稼働が確認できない場合は移動を拒否します。
- キーはGit対象外の `.env`。仮想環境や生成ログは共有せず、requirementsから用意します。
- 今回の統合版の実機・実発声は未検証です。

[最新の統合内容・実機起動方法](docs/yoshida_language_actions/presentation統合と実機調整の反映_20261216.html)

---

# 日本語音声でGo2を操作する

Go2のカメラ・音声・LiDARなどを内部PCの変更なしで外部から利用する方法と実機の確認結果は、[外部プログラム利用機能の調査資料](docs/Go2_外部プログラム利用機能調査.md)にまとめています。

Whisperで音声を日本語のテキストにし、OllamaでGo2への指示に分類します。Pythonが速度と時間を決め、公式SDKのDDS通信でGo2に送信します。WebRTCのデバイスキーは使いません。

音声操作は `go2_voice.py`、カメラ単体表示は `make_code/camera/go2_camera.py` で実行します。

## プレゼン用ライブモニター

このリポジトリのルートで起動し、端末に表示されたURLをブラウザで開きます。モニターは `127.0.0.1` で待ち受けます。

```bash
python3 go2_presentation.py --demo
```

実機では、Go2接続用のPython環境を使い、`--demo` を外します。NIC名は実機を接続した側のものを指定します。

```bash
export GO2_NET_IF=enx...
.venv/bin/python go2_presentation.py
```

モニターはGo2の運動状態と前方カメラを取得します。移動・旋回・静止は計測速度で判定します。音声と離隔の欄を更新するには、音声操作と呼びかけ機能を使う各端末で、モニターの起動時に表示される `export GO2_PRESENTATION_SOCKET=...` の行を実行してから、次のコマンドをそれぞれ起動します。モニターを再起動したら、新しく表示された `export` の行を使います。

```bash
# 音声操作の端末。Enterで録音します。
.venv/bin/python go2_voice.py

# 呼びかけの端末。UWBの受信と離隔判定を確認します。
.venv/bin/python go2_owner_call.py --net-if enx... --dry-run
```

呼びかけ音声も確認する場合、PC再生では `--dry-run` を `--speaker pc` に置き換えます。Open JTalkまたはeSpeak NGで音声合成し、PCの音声出力で再生します。Go2本体から再生する場合は、Go2用SDKが使える仮想環境に `make_code/perception/src/owner_call_requirements.txt` の依存関係を追加し、`--dry-run` を `--ip <Go2のIPv4アドレス>` に置き換えます。機体がAES鍵を要求する場合は、その端末で `UNITREE_GO2_AES_KEY` を設定します。

Ubuntuで音声合成環境が必要な場合は `python3 make_code/perception/src/prepare_open_jtalk.py` でOpen JTalkをリポジトリ内に展開できます。

離隔判定の既定条件は、推定距離3 m以上を最初に観測してから5秒以上が経過し、直近5秒の欠測時間が50%以下で、新しい有効な距離が届いていることです。2 m以内に戻ると再度呼びかけできるようになります。最後に発声した音声は、Go2本体またはPCへの再生処理が完了したときに更新します。音声指示のSDK関数欄は、実際に呼び出した関数を順に表示し、連続する同じ関数呼び出しはまとめて表示します。

## カメラ映像を取得・表示する

Go2とPCを有線で接続し、PCのGo2側NICに `192.168.123.99/24` などGo2と通信できる未使用のIPv4アドレスを設定してください。NIC名とアドレスは `ip -br -4 addr` で確認できます。プロジェクト直下の `.env` にある `GO2_NET_IF` を利用します。指定の優先順位は `--net-if`、環境変数 `GO2_NET_IF`、プロジェクト直下の `.env`、`192.168.123.0/24` のNICの自動検出です。環境変数を空にすると `.env` を使わず自動検出します。

このPCでは既存の `.venv` を利用できます。映像配信は同梱の公式SDKとCycloneDDSを使用し、`--check` の画像復号やJPEG以外の画像形式の変換には既存のOpenCV・NumPyを使用します。

まず画像を1枚取得・復号して確認します。成功すると解像度とバイト数を表示して終了します。

```bash
cd ~/pyhai_go2_workspace
.venv/bin/python make_code/camera/go2_camera.py --check
```

続けてブラウザへの映像配信を起動します。

```bash
.venv/bin/python make_code/camera/go2_camera.py
```

端末に表示される `http://127.0.0.1:8080/?token=...` をこのPCのブラウザで開いてください。Go2から画像を繰り返し取得してMJPEGとして配信します。ページ内に受信状態やエラーを表示し、受信エラー時は再試行します。終了は端末で `Ctrl+C` です。ロボットの動作指令は送りません。

NICやポートを明示する例：

```bash
.venv/bin/python make_code/camera/go2_camera.py --net-if enx9c69d351a4cf --port 8081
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

## 運動制御系と状態コード

起動時に取得APIの `CheckMode()` で運動制御系を確認します。`mcf` の場合、`SportModeState.error_code` を基本動作のモード値として扱い、以下の値と、その間の変化を許可します。これにより、`2010` で起動した場合や、立ち上がり・歩行・停止で値が変わった場合も、コードが変わったことだけを理由に中断しません。

| 状態コード | mcfでの対応名 |
| --- | --- |
| `0` | Idle |
| `100` | FreeWalk |
| `1001` | Damp |
| `1002` | StandUp |
| `1004` | StandDown |
| `1005` | Move |
| `1013` | BalanceStand |
| `2006` | StandDown（下降中） |
| `2010` | ClassicWalk（階段歩行対応） |

対応名は[非公式のmcf解析資料](https://legion1581.github.io/unitree_webrtc_sdk/go2/sport/#current-motion-mode)に基づきます。[公式SDKのメッセージ定義](https://github.com/unitreerobotics/unitree_sdk2_python/blob/master/unitree_sdk2py/idl/unitree_go/msg/dds_/_SportModeState_.py)には、各番号の意味は列挙されていません。全機種・ファームウェア共通の正常判定ではなく、本体やUnitree Goアプリに警告があれば、その内容も確認してください。

`mcf` 以外の制御系では、従来どおり状態コード `0` だけを許可します。制御系の取得に失敗した場合や、上表以外の状態コードを受信した場合は中断します。SDKのAPI応答は引き続き `0` だけを成功として扱います。`--check` は停止を含む動作指令やモード切替を送信しません。

従来の「開始時のコード100を個別に許可して固定する」方式を使う場合だけ、次を指定します。通常のmcf音声操作では、この指定は不要です。

```bash
.venv/bin/python go2_voice.py --check --allow-state-code 100
.venv/bin/python go2_voice.py --allow-state-code 100
```

この指定は自動判定の代わりに、開始時のコード（0または100）へ固定します。その後に別の値へ変わった場合は、0への変化も含めて停止します。どちらの方式でも、距離制限・状態の鮮度・数値の検査は有効です。

## 30cm範囲の設定

直進速度は0.15 m/s、通常は1秒です。起動中の前進・後退の指令距離の合計を25cmに制限し、30cmに対して5cmの停止余裕を残します。1回目の指令が15cmなら、2回目は残り10cmまでです。前進後に後退しても、消費した指令距離は戻しません。実際に動かなかった場合も消費します。

Go2の状態値で開始位置からの平面距離を継続監視します。25cmに達したとき、状態受信が0.5秒途切れたとき、または許可範囲外の状態コードを受信したときは停止を要求し、その起動中は動作を再開しません。開始位置は自動で取り直しません。再起動すると現在位置が新しい開始位置になります。

旋回は0.2 rad/sで0.5秒です。直進距離の指令枠は消費しませんが、位置の監視は行います。音声認識・Ollamaの処理中や入力待ちにも位置と通信を監視します。終了・例外時は停止を要求します。

**これはソフトウェアによる制限です。物理的に必ず30cm以内で停止する保証はありません。** 位置推定誤差、滑り、制動距離、通信断、リモコンや別プログラムからの指令は制御しきれません。監視もGo2が返す状態に依存します。現場で実際の動きを確認し、必要な場合はリモコンから停止してください。

SDKの `Move` は応答を待たないため、送信成功だけで実際に動いたとは判定しません。指令前後の状態値による位置差を表示します。旋回や移動していない場合も、この表示から実動作を保証するものではありません。

## 初学者向けの読み方

`main` が全体の流れです。`record` が録音、`classify` がOllamaへの問い合わせ、`Robot` がGo2との通信、`SafetyGuard` が距離と状態の検査です。定数はファイルの上部にまとめています。`--help` でオプションを確認できます。

2026-12-16の確認では、このPCの依存ライブラリ・保存済みWhisperモデル・マイク入力形式・Ollamaの指示分類を確認し、`eth0` 経由の実機 `--check` も成功しました。実機確認時は制御系 `mcf`、状態コード `100` でした。`2010` での起動と基本動作中の状態変化は、SDKを置き換えたテストで検証しています。今回の修正後の実機での移動・姿勢変更は未確認です。

実機へ動作指令を送らない回帰テスト：

```bash
.venv/bin/python -B -m unittest test_go2_voice -v
```
