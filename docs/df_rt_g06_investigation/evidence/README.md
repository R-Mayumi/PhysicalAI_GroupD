# 公開用の要約証跡と差分

2026-12-22 JST。大学PCのG06調査で得た結果から、Git上で参照する要約・比較結果・環境lock・修正差分をまとめた。

| ファイル | 内容 |
|---|---|
| [SUMMARY.json](SUMMARY.json) | 採用commit、探索範囲、部品検証、新規LLM比較と未検証範囲 |
| [ARCHIVE_IDENTITIES.json](ARCHIVE_IDENTITIES.json) | 外部媒体7書庫の全体SHAと、探索済み原本との一致 |
| [development-records-summary.json](development-records-summary.json) | 新規開発記録ZIPの9ファイル、SHA、未発見品、版差、教室画像からの補助計算 |
| [comparison-results.jsonl](comparison-results.jsonl) | このPCで新規測定した14入力×2方式の28応答・判定・反例 |
| [requirements-formal.lock.txt](requirements-formal.lock.txt) | 形式計画環境の最終10パッケージと取得wheelのSHA |
| [requirements-asr.lock.txt](requirements-asr.lock.txt) | ASR環境の最終23パッケージと取得wheelのSHA。PyAV17.1.0を含む |
| [native_audio.patch](native_audio.patch) | G06固定版に対するNative音声設定の変更3件 |
| [native_audio_files.json](native_audio_files.json) | 上記3件の変更前後SHA |
| [SHA256SUMS](SHA256SUMS) | このディレクトリのファイル台帳。自身を除く |

## 結果の範囲

公開マップ・時計・MCP未準備時拒否・ASR・形式計画・Native通知音は部品ごとの確認。新規LLM比較は直接6/14・構造化6/14の意味適合だった。B02/B03がないためG06の物理閉ループはBLOCKEDで、講義ノートブックも未取得。基準機の測定を大学PCの成功として扱っていない。

環境lockは調査時に取得したLinux x86_64のwheelに対応する。形式計画はPython3.10、ASRはPython3.12で検証した。別のPython・OS・CPU向けのwheelまで列挙する汎用lockではない。Graphvizのnative dotと図の表示は未検証。

## Native音声差分の確認

差分の対象はG06 commit `93337e65da3ba821b9e4aaa48cdfdd139b0d281e` の3ファイル。

- `sim/execution/play_demo_wav.py`
- `sim/execution/supervisor.sh`
- `local.env.example`（秘密を含まない設定例）

同commitのG06作業コピーのrootで確認する。

```bash
git apply --check /path/to/native_audio.patch
```

Nativeの通知WAV書込み・drain・解放、Python構文、Supervisorのbash構文を確認した。WSLgやOwner Callを含む全体の回帰は未検証。技能・監視モジュール・鮮度・距離条件・停止判定は変更していないが、Supervisorの音声設定部分は差分に含まれる。

## ローカルの原始証跡

調査書に出てくる原始ログ・元資料・PCAP等の保存先は、調査PCのworkspace配下にある以下の領域。これらの全ファイルをGitに収録したものではない。

| ローカル保存先 | 内容 |
|---|---|
| `artifacts/df_rt_g06_investigation/20261221T171152+0900/` | 初回のPPT・固定ソース・部品試験 |
| `artifacts/df_rt_g06_investigation/20261221T173241+0900_completeness_audit/` | 網羅性点検・実ブラウザ・音声接続 |
| `artifacts/df_rt_g06_investigation/20261221T174413+0900_asset_search/` | Git／ローカル探索・Whisper復元 |
| `artifacts/df_rt_g06_investigation/20261222T105553+0900_external_media/` | 外部媒体探索・専用環境・Native音声・新規比較 |
| `artifacts/df_rt_g06_investigation/20261222T151525+0900_development_records/` | 新規開発記録ZIPの受領・本文／ノート・埋込み検査・教室画像の補助計算 |

公開対象は上の表にある要約ファイル等。モデル・venv・配布ZIP・PPT原本・録音録画・全生ログ・PCAP・共有URL・認証情報は含めていない。共有資料の受領と照合条件は [追加提供資料一覧](../REQUIRED_MATERIALS.md) を参照。

## 公開ファイルの照合

このディレクトリで実行する。

```bash
sha256sum --strict -c SHA256SUMS
```
