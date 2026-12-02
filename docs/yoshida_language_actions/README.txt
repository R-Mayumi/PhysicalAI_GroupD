Go2 自然言語アクション Yoshida共有版 v0.3.0
更新日：2026-11-29

対象プログラム：リポジトリ直下の go2_voice_Yoshida.py
行番号付き解説：このフォルダの 開発ガイド_v0_3_0.html をブラウザで開く。
このHTMLはGitHub上ではソース表示になるため、cloneまたはダウンロード後に開く。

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

--checkは状態受信とAPI確認のみで、停止を含む動作指令は送らない。
既定の右旋回は0.1rad（約5.7度）で、90度ではない。
距離・角度は速度×時間の指令値。目標への到達を保証する位置制御ではない。

このリポジトリに追加したテスト
python -m unittest discover -s tests_yoshida -p 'test_*.py' -v

16件。SDKの代替応答を用いた送信引数・動作間停止・異常・中断・CLIなどの検査。
実SDKを通す通信試験ではない。マイク・Ollama実モデル・実機を必要としない。
別途、作成元の数値・命令解釈などの回帰25件も実施し、計41件成功。
回帰25件のテストファイル自体は、この追加分には含めていない。
旧ファイルと新ファイルで引数が異なるため、既存の共通READMEのgo2_voice.py用
コマンドを、そのままYoshida版へ読み替えず、この手順を使用する。

変更履歴
v0.2.0：命令解釈・数値検査・模擬記録のみ。実機送信なし。
v0.3.0：SDK接続・状態受信・送信・監視を追加。
各動作後に停止を要求し、低速度が継続することを確認してから次へ進む。
停止確認できない場合は後続を中止。通信断時の停止到達は保証できない。
元の分割版や別プロジェクトのGit履歴は、このリポジトリにはコピーしていない。
