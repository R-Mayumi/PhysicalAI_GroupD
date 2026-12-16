# Go2の前方カメラによる歩行支援

Go2の前方RGB画像を外部PCで取得し、OpenRouterのVLMで周囲を認識します。視覚障害のある利用者に、段差や障害物の位置、接近物の方向などをGo2本体のスピーカーから短い日本語で伝えます。

| モード | 機能 | 現在の設定 |
| --- | --- | --- |
| Mode 1 | 周囲の様子を一度説明する | 最新画像1枚で単発推論 |
| Mode 2 | 路面や通路をふさぐ物など、歩行環境の変化を監視する | 10枚・毎秒1枚取得・推論間隔6秒 |
| Mode 3 | 自転車や人の接近、通路への進入などを優先して監視する | 4枚・毎秒2枚取得・推論間隔2秒 |

`config.yaml` に共通モデルと監視モードの設定、`prompts/` にモード別の観察・発話基準があります。推論間隔は目安で、前回の応答を待って次の推論を始めます。

## スピーカー単独テスト

入口は [go2_speaker_test.py](go2_speaker_test.py)、実処理は [src/go2_speaker.py](src/go2_speaker.py) です。カメラやVLMを起動せず、既定の短文、`--text` の文字列、または `--wav` のPCM WAVをGo2本体へ送れます。

**現在の標準は、設定済みAES鍵でWebRTC接続し、AudioHubの拡声器APIで再生する方式です。この経路で本体から音声が出ることを利用者が確認済みです。** `.env` を設定したこのPCでは、プロジェクト直下から次を実行できます。

```bash
make_code/perception/data/speaker_env/bin/python make_code/perception/go2_speaker_test.py --volume 3
```

### このPCの既存環境を使う

既存の `.venv` と同じPython 3.10環境、NumPy、PyAV、FFmpeg、Unitree SDKを利用します。初めに既存のeSpeak NGを試しましたが、日本語が聞き取りにくかったため、Open JTalkの実行ファイル・辞書・音声モデルだけを `data/open_jtalk/` へ配置しました。システム全体へのOpen JTalkのインストールは行っていません。

音声合成の `auto` は、既存またはこのディレクトリ内に配置されたOpen JTalkを優先します。それが利用できない場合は既存のeSpeak NGを使います。eSpeak NGはCondaから直接初期化すると停止したため、その処理だけを既存の `/usr/bin/python3` の子プロセスで実行します。いずれも一時WAVを生成し、PCのスピーカーは開きません。`--tts open_jtalk`、`--tts espeak` でも明示できます。起動時の自動インストールはしません。

WebRTC送信用ライブラリと `python-dotenv` が既存環境に見つからなかったため、不足分はこのディレクトリ内の `data/speaker_env` に追加しました。既存環境のパッケージは変更していません。以下はプロジェクト直下から実行します。

```bash
cd /home/scg-hp2/pyhai_go2_workspace
```

このテスト用環境を再作成する場合だけ、次を実行します。

```bash
.venv/bin/python -m venv --system-site-packages make_code/perception/data/speaker_env
make_code/perception/data/speaker_env/bin/python -m pip install -r make_code/perception/src/requirements.txt
```

このUbuntu環境でローカルのOpen JTalkを再配置する場合：

```bash
python3 make_code/perception/src/prepare_open_jtalk.py
```

APTに登録済みのパッケージ情報とUbuntuの配布元を使い、取得したパッケージのSHA256を照合して `data/open_jtalk/` に展開します。`apt install` は実行しません。パッケージのバージョンと取得元は `data/open_jtalk/packages.json` に記録します。初回の取得にはネット接続が必要です。

### 補助：鍵なしで確認するDDS経路

今回の標準経路はAES鍵を使うWebRTCです。以下は既存SDKで直接送る場合の補助的なテストです。

```bash
make_code/perception/data/speaker_env/bin/python -B make_code/perception/go2_speaker_test.py \
  --transport dds --net-if eth0 --volume 3 \
  --text "ゴーツーの音声テストです。" \
  --report make_code/perception/logs/speaker_dds_test.json
```

`eth0` はこのPCで確認した有線NICです。別PCでは接続先に合わせてください。DDSは既存のUnitree SDKからAudioHubの拡声器APIへ音声を送ります。Go2側に追加ソフトを入れず、音声ファイル登録APIも使用しません。このAPI定義は[WebRTCドライバのAudioHub実装](https://github.com/legion1581/unitree_webrtc_connect/blob/v2.3.0/unitree_webrtc_connect/webrtc_audiohub.py)を参考にし、実機でも応答を確認しています。

`--volume 3` はテスト中だけ音量を3/10にします。元の音量を取得しておき、正常終了・送信失敗時に復元します。音量変更の反映には遅延があるため、取得値で反映を確認します。指定しなければ音量を変更しません。

音声ファイルを使う場合は `--text` の代わりに `--wav` を指定します。例えば、このPCの既存テスト音声は `/usr/share/sounds/alsa/Front_Center.wav` です。

### WebRTCの鍵を配置する場所

[.env.example](.env.example) を参考に、**`make_code/perception/.env`** を作成します。実際の鍵はこの `.env` にだけ保存し、Gitやチャットに含めないでください。

```dotenv
GO2_NET_IF=eth0
UNITREE_ROBOT_IP=192.168.123.161
UNITREE_GO2_AES_KEY=ここを機体固有の32桁の16進数の鍵へ置き換える
```

`UNITREE_GO2_AES_KEY` はWebRTCのAES-128鍵です。シリアル番号やアカウントのパスワードとは別です。ドライバ側の名前 `UNITREE_AES_128_KEY` も読み込めますが、同じ鍵を両方に設定する必要はありません。

設定は、プロジェクト直下の `.env` に `perception/.env` を上書きして読み込みます。したがって、ルートに設定済みの `OPENROUTER_API_KEY` は、子のファイルに記載しなければ引き継ぎます。スピーカーテストで `--env-file` を指定した場合は、そのファイルだけを読みます。接続先IPは `--ip`、環境変数、設定ファイルの順で優先します。

```bash
make_code/perception/data/speaker_env/bin/python -B make_code/perception/go2_speaker_test.py \
  --transport webrtc --env-file make_code/perception/.env --volume 3 \
  --text "ゴーツーの音声テストです。" \
  --report make_code/perception/logs/speaker_webrtc_test.json
```

このPCからの接続確認では `192.168.123.161:9991` が応答し、鍵が必要な `data2=3` の方式でした。`192.168.123.18` には疎通しましたが、確認したWebRTCポート9991・8081は閉じていました。鍵がない場合・違う場合は、その理由を表示し、鍵の値をエラーメッセージに含めません。[ドライバの接続・鍵の説明](https://pypi.org/project/unitree_webrtc_connect/2.3.0/)

既定の `--webrtc-playback audiohub` は、認証済みのWebRTCデータチャネルからAudioHubの4001（拡声器開始）、4003（WAV分割送信）、4002（拡声器終了）を呼びます。音声ファイル一覧へ登録するAPI 2001は使いません。API応答は再生完了の通知ではないため、音声の長さに2秒を足した時間、接続と音量を維持してから終了します。

以前の音声トラック方式は `--webrtc-playback stream` で比較できます。約9秒の無音区間を送りますが、今回の実機では短い音声が聞こえない例がありました。現段階の標準にはしていません。

### 確認結果と確認が残る点（2026-12-09）

| 項目 | 結果 |
| --- | --- |
| 音声合成 | eSpeak NGは出音したが聞き取りにくいとの報告あり。現在はローカル配置のOpen JTalkで約4.3秒の日本語WAVを生成できる。 |
| 本体の音量取得 | 既存SDKのVUI APIで応答コード0、初期音量0を確認。 |
| DDSからの音声送信 | AudioHub API 4001（開始）、4003（音声）、4002（終了）の成功応答を確認。 |
| 本体での音声出力 | DDSのテストに加え、設定済みAES鍵でWebRTC接続しAudioHubから再生したテストでも、利用者から「音声が出た」との確認あり。 |
| 音量の復元 | テスト後に音量0を確認。反映遅延を待って確認する処理を追加。 |
| WebRTC | 設定済みAES鍵で認証・接続が成功。音声トラック方式とAudioHub方式を比較し、出音を確認したAudioHub方式を標準にした。 |
| 日本語の明瞭さ | 現段階は出音確認を優先。内容の聞き取りやすさ・固有名詞・歩行支援の文面は、別途評価が必要。 |

`--report` は送信経路、API結果、音量などをJSONで保存します。プログラムだけでは実際に聞こえたことを証明できないため、`audible_confirmation` は `not_confirmed` と記録します。聞き取り結果は別に記録してください。移動や姿勢変更の指令は、このテストから送信しません。

実機へ接続しない回帰テスト：

```bash
make_code/perception/data/speaker_env/bin/python -B -m unittest discover \
  -s make_code/perception/tests -p 'test_*.py' -v
```

## 監視と音声

Mode 1〜3 は、Go2のカメラに接続できるNICとスピーカー用の設定に加え、環境変数または `.env` に `OPENROUTER_API_KEY` が必要です。スピーカー単独テストと同じPython環境で、リポジトリ直下から実行します。

```bash
make_code/perception/data/speaker_env/bin/python make_code/perception/mode1.py
```

監視する場合は `mode2.py` または `mode3.py` を指定し、Ctrl+Cで終了します。全モードの音量は `config.yaml` の `speech_volume` に0〜10の整数で指定します。同梱の設定値は `3` です。`null` または項目を省略すると、本体の現在の音量を使います。音量を変更した場合は音声接続を閉じるときに元の音量へ戻します。

推論回数を限定した動作確認では、`--max-inferences` を指定します。以下は各モードで最大2回の推論を試み、待機中の通知を処理してから終了します。通常の連続監視ではこの指定を省略します。

```bash
make_code/perception/data/speaker_env/bin/python make_code/perception/mode2.py --max-inferences 2
make_code/perception/data/speaker_env/bin/python make_code/perception/mode3.py --max-inferences 2
```

失敗した推論も上限回数に含めます。限定実行でカメラを取得できない場合、または全推論が失敗・期限切れだった場合は、エラー終了します。Mode 2・3のプロンプトは推論ごとに `speak` を1回要求します。危険候補がある場合は `kind: warning` と今回の候補の `hazard_key`、通常の環境説明は `kind: description` と空の `hazard_key` を使います。危険候補がなくても、見えている周囲の様子を読み上げられます。

全モードで、既存のWebRTCドライバをDDSカメラの初期化前に読み込みます。このPCではDDS初期化後にドライバを初めて読み込むと音声接続がタイムアウトし、読み込み順を変更するとカメラと音声を併用できることを確認しました。音声は設定済みAES鍵と、スピーカー単独テストと同じ `speaker_env`・AudioHub経路を使います。

Mode 2・3は最新の観測時刻、環境要約、危険候補を `data/world_state.json` で共有します。受理した推論の画像枚数・応答の経過時間、重要イベント、通知履歴は `logs/` にJSONLで記録します。発話中も画像取得と推論を続けます。`config.yaml` の `warning_cooldown_seconds` は既定値 `0` で、同じ警告も次の推論で繰り返し発話できます。`25` にすると、従来どおり同じ警告を25秒間抑制し、緊急度が上がったときは再通知します。

発話は重ならないように順番に再生し、待機中の通知は最大1件、後から届いた新しい内容に置き換えます。期限内の緊急警告は通常の説明より優先します。期限切れの結果や解消済みの危険候補は破棄するため、推論間隔が発話間隔になるとは限りません。同梱の推論間隔はMode 2が6秒、Mode 3が2秒ですが、実際の頻度はAPI応答・音声合成・再生時間にも左右されます。

`config.yaml` の `announce_api_cost` が `true` のとき、Mode 2・3は終了時に、その監視セッションのAPI使用料の概算を米ドルで読み上げます。`false` でオフにできます。OpenRouterの応答に含まれる `usage.cost` を合計し、金額を確認できなかった応答があれば併せて伝えます。Ctrl+Cで終了したとき、送信済みの推論があれば費用の応答を待ってから読み上げます。 [OpenRouterの使用量と費用](https://openrouter.ai/docs/cookbook/administration/usage-accounting)

| 音声接続 | 処理 |
| --- | --- |
| `persistent`（監視の既定値） | 監視開始時にWebRTCを接続し、発話間も接続を維持する。既定のAudioHub方式で発話ごとに拡声器を開始・終了する。送信前や分割送信中に期限切れになった警告は破棄し、監視終了時に切断する。 |
| `per_utterance` | 発話ごとに接続・切断する。Mode 1と単独のスピーカーテストはこの方式を使う。監視でも `config.yaml` の `speech_connection` で選べる。再生は既定のAudioHub方式を使う。 |

音声トラック方式で使う約9秒の無音区間は、Go2で新しいストリームの冒頭が欠ける場合に備えたドライバ既定の処理です。現在の既定のAudioHub方式には、この無音区間はありません。監視モード全体での通知の遅延・音切れ・期限切れの扱いは、引き続き実機で確認してください。 [WebRTCドライバの音声再生仕様](https://pypi.org/project/unitree_webrtc_connect/2.3.0/#go2-audio-playback)

## 実機で確認すること

| 確認項目 | 見るポイント |
| --- | --- |
| 発話の遅延と音切れ | 初回、発話が続くとき、長時間無音の後、再接続後に、画像取得からGo2で音が出るまでの時間と冒頭・末尾の欠けを確認する。 |
| 通信の途切れ | 切断後の次の警告で再接続できるか、期限切れや解消済みの警告が発話されないかを確認する。 |
| 通知の適切さ | 段差、通路の障害物、自転車の横切りを使い、警告漏れ・重複・不要な発話を確認する。方向と内容の分かりやすさは利用者の意見も聞く。 |
| 接続方式の比較 | 本番機のファームウェアとネットワークで、常時接続と発話ごとの接続の遅延、音切れ、長時間動作を比較する。 |
| 終了時の使用料 | 読み上げた金額をOpenRouterの利用履歴と照合し、設定をオフにした場合と推論中に終了した場合も確認する。 |

## Mode 1〜3の動作確認結果（2026-12-09）

このPCの既存 `data/speaker_env` と設定済みAES鍵を使い、WebRTCのAudioHub経由で確認しました。音声合成は `data/open_jtalk/` に配置したOpen JTalkです。

| モード | 実機で確認したこと | 利用者による聞き取り |
| --- | --- | --- |
| Mode 1 | 画像1枚による環境説明、音声送信、正常終了。修正後の音声は約11.7秒。 | 説明が聞こえた。 |
| Mode 2 | 10枚の画像を使った推論2回、World State更新、通路の障害物に関する警告1件、終了時の費用読み上げ。 | 警告と費用の両方が聞こえた。 |
| Mode 3 | 4枚の時系列画像を使った推論2回、World State更新、終了時の費用読み上げ。この場面ではモデルから警告の要求なし。 | 費用の読み上げが聞こえた。 |

Mode 1・2は音量3、Mode 3はその時点の設定値10を使用し、各回の終了時に元の音量0への復元処理が成功しました。限定実行はどちらも `--max-inferences 2` で正常終了しています。推論と通知のログ、および今回の確認結果は `logs/` に保存しました。

次の2点を共通処理で修正しました。

- **カメラと音声の初期化順**：修正前のMode 1では2回とも音声のICE接続がタイムアウトしました。カメラ初期化前にWebRTCドライバを読み込むように変更し、Mode 1〜3でカメラとAES音声の併用を確認しました。ネイティブライブラリ内部の原因までは特定していません。
- **推論中にCtrl+Cを押した場合の費用集計**：Python 3.10では送信済みの推論タスクまで取り消され、実際には費用がある応答を待たずに0米ドルと読まれる事象を模擬APIで再現しました。最初のCtrl+Cでは監視タスクだけを停止し、送信済みの応答を受け取ってから費用を読み上げ、音声接続を閉じます。実際のSIGINTを送る回帰テストで修正を確認しました。

回帰テストは、3つの入口、モードごとの画像枚数、発話中の撮影・推論、警告の重複抑制と緊急度上昇、期限切れ・解消済み警告の破棄、限定監視の終了処理、Ctrl+C時の費用待機、音声接続と音量復元を含む **29件が成功**しました。

Mode 3での接近・横切りに対する警告の適切さ、長時間監視、実機での切断復帰、費用とOpenRouter利用履歴の照合は未確認です。
