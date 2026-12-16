# Go2 の名前付き移動

[`goto.py`](goto.py) は、[`map.json`](map.json) に登録した領域名を指定して Go2 を移動させます。`region` には目的地の `x`、`y`（メートル）と `yaw`（ラジアン）を登録します。`object` は観測対象の一覧、`object_connection` はどの領域からどの対象を観測できるかを示します。

## 実行方法

1. 外部アプリで Go2 の初期位置と向きを設定し、Localization を開始します。
2. `map.json` の見本座標を、使用中の地図に合わせて設定します。
3. ROS 2 が使える実機環境で、リポジトリのルートから実行します。`位置A` は登録した領域名に置き換えられます。

   ```bash
   .venv/bin/python make_code/navigation/goto.py 位置A
   ```

- `--map PATH` で別の地図ファイルを指定できます。
- Navigation が開始済みの場合は `--navigation-running` を付けます。
- `--timeout 秒数` で到着待ち時間を変更できます。既定は120秒です。

到着時の終了コードは `0`、移動失敗や地図の不備では `1` です。
