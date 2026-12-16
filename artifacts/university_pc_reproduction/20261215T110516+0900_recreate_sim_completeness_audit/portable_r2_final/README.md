# Native可搬入力 R2（追加監査後）

R1の通常STOP検出、終了済みready拒否、HTTP異常本文保全、HTTP総期限を修正。P01実行中STOPと実LLM推論中STOP、実HTTP80秒timeout/遅い分割応答を追加確認した。固定モデル/Prompt/Schema/制御/閾値は変更していない。

R2は配置driverの後でr2_updates/を適用する。元ZIPと原本manifestは変更しない。展開直後のRECREATE_SIM.sh verify-assetsはSOURCE_INPUT_MANIFEST.sha256の入力整合だけを検査し、Native実行や検収PASSを意味しない。現地build・検収の結果は各PCで新規生成する。

P02入口では今後の実行前後に64個の現地指紋とNTP/clocksourceを記録する。前回P02の欠けた事前記録を作り直したものではない。今回の補助処理確認はmetadata-onlyで、P02の再運動は行っていない。

同PCの新規rootでllama-server/観測器のソース再buildとP01/LLMの通常入口を確認。N01本体のABI/GPU/性能と正式P04は未検証。Royの別途承認なしにP04を実行しない。第四部の距離不足、第五部Dの未完了、ENV09 BLOCKEDとN02の既知判定を保全する。

以下は元の再構築手順（R2の修正を上記のとおり追加適用）。

# N01再構築用の可搬資産

受領ZIP、採用source、native差分、第三部の構築script/依存source/取得台帳、Conda629 package lock、Python lockを含む。venv、build/install、Windows DLL、GGUF本体、今回のPASS statusは含めない。GGUFはMODEL_FETCH_RECIPE.jsonの固定URL/rev/bytes/SHAで別取得する。N01での実ビルド・検収は未実施。

1. MANIFEST.sha256を照合する。第三部原本ZIPを既知SHAで照合し、THIRD_PART_REBUILD_REFERENCE.mdとthird_part_build_scripts/、third_part_patches/、third_part_dependency_sources/、third_part_downloads/で新規第三部を構築する。旧文書の絶対X問題は新L13で開始基準ΔXに解決済み。旧文書にある629 package Condaはlocks/ros_ai_conda.lock.jsonが正本。新PCではros_ai_explicit.txtを使い新しいprefixを作成し、lockのSHAを照合する。管理者操作や既存prefix更新は行わない。
2. 第三部sources/archivesの固定SDK sourceを展開し、新Conda Python3.10でenvs/go2_simとgo2_contractを新規作成。locksのrequirementsを各venvへ導入し、SDK1.0.1は公式814556d… sourceを別途導入する。既存B venvをコピーしない。freezeの旧editable pathは取得元の参照で、新PCの配置先ではない。
3. 新規第四〜六部候補を準備する（この処理はSimulator/LLMを起動しない）:

```bash
python3 bootstrap_native.py --bundle "$PWD" --destination /path/to/new-candidate --third-root /path/to/third-session/workspaces/DTEAM_GO2_STANDARD --ros-prefix /path/to/new-ros-ai
```

4. 新候補scripts/l15_build.py→l15_build_metadata.py、l16_build.pyを順に実行しnative buildを行う。GGUFを固定SHAで照合してdownloadsへ置き、入力照合結果をL15/preflightへ記録する（--modelで既存正規資産を渡す方法もある）。同じ通常利用者の描画sessionとuser/PID/net namespaceが利用可能なことを実測する。
5. 新候補のRECREATE_SIM.shのみを通常入口とし、現地で共通契約・隔離→LLM→非運動認知→静止知覚→P01→P02を独立検収する。旧PASSを新PCのPASSにしない。第四部固定閉ループの失敗0.499826mと第五部D打切りを保全し、閾値/Prompt/API/モデルを変更して合格にしない。第六部P04はRoyの別途明示承認なしには実行しない。

新規配置・原本照合・パス再構成は同PCの別rootで確認する。N01でのABI/GPU/性能/正式検収や第七部/実機の成立を保証するものではない。
