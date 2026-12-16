# Native再構築と操作

更新: 2026-12-15T10:53:18.930526+09:00

このrootは再実行でログを上書きしない。過去の施工driverはfresh出力を前提とし、同じrootへ無条件に再実行しない。旧原本・旧PASSは保存し、新しい検証は新規trial IDを使う。

1. session.json、受領ZIP/RELEASE_MANIFEST/SOURCE_PROVENANCE、既設第三部manifestを照合。距離は新L13指示の開始基準world-X ΔX。旧絶対座標による失敗記録は歴史として保存する。
2. 既設第三部 `/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD` とread-only Conda `/home/scg-hp2/miniforge3/envs/ros_ai`、旧Bへのvenv linkを参照。別PCはportable/README.mdと第三部再構築原本に従い新prefix/venvを作る。既存build/install/venvのコピーを再現手順にしない。
3. SDK/MuJoCo/Guide/controls・messages・rosidlの採用版はL13 native_inventoryと旧Conda lock/依存台帳、portable/locks/。ROS側NumPy1.26.4とSDK/MuJoCo側NumPy2.2.6は分離。第4/6部FastDDSは明示XMLなし、第5部は固定loopback XML。R7公式Cycloneとは別運用。
4. Native Vulkan依存は取得済みdebを独立prefix/vulkanへdpkg-deb -x。OS/Conda更新はしない。固定llama archiveを展開しscripts/l15_build.py→l15_build_metadata.pyを新rootで実行。Release/Vulkan/2jobs。PAX完全commitとmetadata patchを照合する。モデルはportable/MODEL_FETCH_RECIPE.jsonの固定rev/2,707,513,696B/SHAで取得し、別モデルを使わない。
5. 第四部観測はscripts/l16_build.pyを新rootで実行。受領observe source＋既設SDK/MuJoCo3.3.6＋独立GLFW、汎用Conda headerは-idirafter、SDK lib検索を先にする。jstestを不要にbuildせずunitree_mujocoをtarget指定。Scene/mesh/制御/gain不変。
6. Native source差分はpatches/とevidence/L23/final-audit-01/native_source_changes.json。ROS/DDSの実パスwrapper、ROS interpreter/site-packages、所有process/出力配置、Wayland frame判別のみ。第四部Prompt/Schema/登録技能・第五部ray定義・第六部admission/物理閾値は固定。

通常利用者の同一描画sessionから、次を唯一の通常入口として使う。namespace不可なら仮想実行を中止し、sudoや大学設定変更で回避しない。

```bash
bash RECREATE_SIM.sh status
bash RECREATE_SIM.sh verify-assets
```

非運動の認知/知覚を確認する場合、端末1で `bash RECREATE_SIM.sh llm`（127.0.0.1のみ）、ready後に端末2で `bash RECREATE_SIM.sh cognitive`（固定立位・拒否のみ）または `bash RECREATE_SIM.sh perception`（静止4場面）。同時Simulatorは禁止、入口のlockで直列化する。通信境界はshared mailboxのみで、isolated loにhost HTTP経路を作らない。

第六部の非運動は `bash RECREATE_SIM.sh p01`、実検収後の静止は `bash RECREATE_SIM.sh p02`。新規trial/原本検収器の結果を保存する。固定技能はこれらではdispatchしない。今回の失敗後、第四部運動の反復入口は用意していない。

停止は `bash RECREATE_SIM.sh stop`。所有markerだけを書き、今回のworkerは処理中の最大80秒HTTP要求が完了または失敗してから所有serverを回収する。各trialのcleanup/outer.exitを確認する。終了codeやneutral送信のみを物理停止証拠にしない。他者processをkillしない。

`bash RECREATE_SIM.sh p04-readiness` はBLOCKED/exit42。Royの明示承認なしに正式P04を実行しない。承認後も現地P01/P02、正式用path/interpreter/freeze、隔離、回廊、時計、停止観測を再照合し原本T01から順次実行する。N02の旧PASSを入力の成功条件にしない。

今回のL18 FAILは0.174mmの最終距離不足、L20 FAILはDの140token打切り。閾値・技能・Prompt・max_tokensを変更して合格にしない。L07-G04は自然言語禁止/完了goal再入を拒否できない既知FAIL。ENV-09、第七部、実機安全とOneDrive公開は別の課題。

portable/の新root展開試験は成立（現地測定PASS数0を維持）。N01での実ビルド・ABI/GPU/性能検収は未実施。モデルとbase lockの取得通信は仮想試験と分離する。生ログ/PCAP/GGUFはGitへ追加・自動公開しない。
