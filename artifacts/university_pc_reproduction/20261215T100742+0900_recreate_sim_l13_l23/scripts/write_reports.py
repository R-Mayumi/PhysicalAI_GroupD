import json
from ops import ROOT,STANDARD,PRIOR,now
states=json.loads((ROOT/'loop_results.json').read_text())
details={
'L13':'''受領outer ZIPは9,665,046B、観測SHA fe48704f4d7bc336eb9c05a52377f02b786de775c0d79d97398aa9dc22c4bdb2。配布3 ZIP、release151件、SOURCE_PROVENANCE133件、公開施工原本6件を照合。originals/を保全しworkspaces/で施工。既設第三部runtime4487件・evidence838件のmanifestも施工前後一致。

新L13と一括指示が明示する開始位置基準world-X ΔXにより旧独立2試行0.503088/0.512475mを再判定PASS。旧絶対Xと旧報告は変更しない。再走行なし。ENV-06の座標解釈残件は解消、ENV-09は班承認・実担当統合証拠が必要なまま。

証拠: evidence/L13/native_inventory.json、distance_basis_reevaluation.json、各照合stdout、session.json。''',
'L14':'''既設Conda Python3.10.13/rclpy3.3.7/NumPy1.26.4、独立ROS overlay、SDK側MuJoCo Python3.17.0/NumPy2.2.6を分離。実import・共有library mapsを保存。既存prefixの変更・downgradeなし。

user/PID/net namespaceの相違、PID1、loのみ、IPv4/6外部経路なし、Domain1/LOCALHOST_ONLY1を実測。第四/六部は明示Fast DDS XMLなし、第五部は既設のfastdds-loopback.xmlを指定。原本契約19/19、各DDS条件で独立5 Topic/10件のUTF-8原文・型・Schema/意味検査成功。RELIABLE/VOLATILE、設定KEEP_LAST10。remote introspectionのhistory=UNKNOWN/depth0を10と偽らない。

EGL受動描画640x480・12actuator有限、終了後process/UDP/TCP残留0。証拠: evidence/L14/native-01/。''',
'L15':'''固定Qwen3.5-4B-Q4_K_M.gguf 2,707,513,696B、SHA 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c一致。HF rev f9f88ac3e234be915e23811a6d28ea287bdb927e。llama.cpp完全commit 59b716523f1ba73be12a9f0f51eb4c072b7fa523の公式archiveをPAX commentで照合。Ubuntu公式libvulkan-dev/glslc/libshaderc1/spirv-headersは独立prefixへ展開しSHA照合。Release GGML_VULKAN=ON、2 jobsでllama-server構築。Windows DLLなし。

archive内CMakeが親Git repoを版と誤認することを実測し、build-info metadataだけを修正。初回のb10-963777b表示と旧binary試験を保全。採用版の表示はb0-59b716523f1ba73be12a9f0f51eb4c072b7fa523（archiveのrevision countは未知）。推論source/重み/Prompt/APIは不変。

127.0.0.1:19677、alias l06-qwen、ctx4096、threads5、parallel1、GPU99、no-warmup/UI/MCP無効、reasoning-budget0/deepseek。Radeon840Mへ33/33layer、model2571.63MiB、KV128MiB、RS50.25MiB、compute78.02MiB。専用VRAM2GiBと共有GTTを使用。/health,/props,原本strict JSON APIはtemperature0/seed42/max_tokens140/cache_prompt false/enable_thinking false/HTTP80秒。実応答7.396881秒、finish=stop、thinkingなし。搭載2.83秒。Windows同一binary/性能との主張なし、CPU fallback不要。

実LLM+Simulator/Guide同時稼働を含む2247観測のMemAvailable最小5.320789GiB。推論中done markerで停止し、その応答完了後server exit0、所有PID/port回収。証拠: evidence/L15/{preflight,vulkan-01,vulkan-02}/、mailboxes/。''',
'L16':'''第四部固有observe/CMakeLists.txt/src/configとl01 scene/meshを独立build。既設SDK b7fec60…・MuJoCo C++3.3.6・Boost1.78・GLFW3.3.6・Conda libraryを接続しldd/readelf保存。C++制御/scene/mesh/gainは変更なし。第五部7rayで代用していない。

隔離内でl01.xmlを単独起動。SDK LowState/Sport実受信・12関節/IMU有限、第四部のC++状態JSONは異なるrevisionを継続取得し鮮度0.6秒内。正入力/技能dispatch0。元の停止方式SIGTERMで回収、残留0。証拠: evidence/L16/{preflight,observe-01}/。''',
'L17':'''原本parser拒否6件とbinding3件成功。Windows/UNC/Jobの役割は所有Native PID、loopback HTTP、共有mailboxへ移植。原本SYSTEM/OUTPUT_SCHEMA/API body不変。*.requestはID1回、*.started、原子的*.answer、props/ready/doneを実装。

実装そのもののfunction ASTによる非運動fixtureで正常・重複・古いanswer/started・不正JSON・HTTP timeout例外・異常HTTP応答・一時ファイル消失を検証。timeoutはHTTP80秒の例外handlerを注入して検証し、実際に80秒待ったtimeout試験とはしていない。実LLMは別証拠。実推論中doneで所有server停止・port0も実測。

実Simulator/Guideは固定立位のみ、実LLM B_blocked=WAIT、C_change=FORWARD_050、D_feedback=WAIT。scene変更後の前進提案をSCENE_CHANGEDで拒否、実dispatch0。自然言語の移動禁止・完了goal再入をproduction admissionがACCEPTEDにする既知G04 FAILも12件の非運動replayで再確認。完了状態はfixtureであり、今回の未達trialを完了実測と呼ばない。

互換失敗safety-01/02はROS/DDS entryのsymlink root解決不一致。実パスwrapperを二段で修正しsafety-03成功。初期2件はSimulator起動前、namespace回収。Waylandの装飾windowをMuJoCo本体と誤認する描画捕捉はwrapper互換差分として修正しL18の実画面を保存。

証拠: evidence/L17/{protocol-01,safety-01,safety-02,safety-03,admission-replay-01,operator-stop-01}/、patches/。''',
'L18':'''事前固定planは独立3運動試行＋拒否1試行、≥2/3完了。candidateのsource/scriptを事前/事後sha256照合。初回で実LLM FORWARD_050→原本ActionRequest→独立admission→固定r1_drive.py→実状態feedbackが接続したが、固定技能がFINAL X BELOW TARGETでexit1。

最終ΔX0.499826m（下限より0.000174m=0.174mm不足）、最大traceΔX0.520317651m、最大横偏差0.053512483m、正入力4.520010866秒、終端最大水平速度0.001222886m/s、実立位・物理停止true、終端gap0.001377669秒。TARGET_REACHED後、neutral/standに移る間の後退で最終下限を下回った。1試行で制御・推定・数値積分・schedulingのどれが根因かは分離できない。GPU遅延を根因と断定しない。

ActionResultはFAILED、TASK_COMPLETE不成立。後続の運動trial-2/3はBLOCKEDとして中止し、合格までの再試行なし。技能/閾値/gain/Sceneの変更なし。独立safety-1はdispatch0・SCENE_CHANGED拒否・正常回収。運動1件＋拒否1件は全て終了し、namespace/UDP残留0。第四部総合はPARTIALのまま、現地閉ループ検収FAIL、既知G04 FAIL維持。

証拠: evidence/L18/acceptance-01/{trial_plan.json,campaign_result.json,trial-1,safety-1}/、failure-analysis-01/result.json。''',
'L19':'''原本MuJoCo Python3.17.0の同一MjDataから生成した7専用rangefinderを使用。既存l01_front_range1本と区別。A=全ray非交差、B=中央と±15度反射、C=中央非交差/30・45度反射、D=欠測UNKNOWN7件。4画像と生sensordata、独立AABB交点比較を保存。入力XML/meshとsimulator.pyの計算不変、scan XML生成は作業コピーのみ。

独立ROS送受信5件のwire SHA一致、原本DetectionResult Schema/意味検査。World State更新4回と0.6秒失効4回。Guide/走行/LLMなし、正入力/dispatch0、namespace/PCAP損失/残留0。ray非交差は移動回廊の安全保証ではない。証拠: evidence/L19/scan-01/。''',
'L20':'''第五部EXTERNAL_ASSETS.tsvが求める第四部planner_interface.py SHA a4b8e1f34460c18f11a958ef5a15427c16479c1ca6215a00fe857c848e28e9cfと、受領/採用sourceの一致を照合。旧文書01079e0…と現施工文書e3ee5add…の版差を実行sourceの版差と取り違えない。元Windows workerの依存hashも一致。

原本4場面を新しい静止sessionで実行し、5件wire、World更新/失効4回、submit時鮮度19.62〜48.08ms、実LLM応答・原本evaluator exit0・回収を実測。ただし原本evaluatorはPlanner完了をassertしていない。A/B/CはFORWARD_050、Dはfinish=length（140token）、decision=null/UNFINISHED。DのJSON正常完了条件はFAILとして、Loop総合をFAILで報告する。連携/観測/回収はPASSと分離。

Bの中央hit0.425mやCの側方hitがあってもモデルは前進を提案した。未知の回廊を安全と推測する理由をrawのまま保全。欠測時の未完了出力も補正・隠蔽・再試行しない。推論結果時には観測が0.6秒で失効しており、鮮度を新規化しない。Guide/技能dispatch0、回避・運動安全は未成立。証拠: evidence/L20/scan-llm-01/とverified/、mailboxes/vulkan-02/。''',
'L21':'''原本A03_R04 P01の正常fixture、discovery timeout、before-send failure、response timeoutがexit0/21/22/23どおり。独立clientでrequest/result原文、request_id、型/QoS、Context/executor終了を検証。原本check_p01.py exit0。原本A02非運動fixture/拒否群も正常終了し、case出力と実wireを保存。

実技能dispatch0、ROSのSUCCEEDED公開0、Simulator/Controller/LLM起動0、物理Topic0。offline measured_result数値fixtureのSUCCEEDEDは非公開のbuilder試験として識別。PCAP損失/外部packet/残留0。P01.statusは現地の実検収後にのみ生成し、N02のPASSファイルをコピーしていない。

出力親directory欠落で最初のshell起動はmkdirで停止した（隔離/ROS起動前）。親を確保したp01-02とfixture-UaYwfSnSが採用証拠。ABI互換はcontract venvのjsonschemaを維持しROS用site-packages/NumPy1.26.4を明示。証拠: evidence/L21/{p01-02,fixture-UaYwfSnS,checks-02,summary}/。''',
'L22':'''原本run_trial.sh p02-01 debug→supervisor prepareを現地構成で実行。事前に現地P01実測からP01.statusを生成し、NATIVE_IMPLEMENTATION_FREEZE.sha256でsrc/監督/環境入口を凍結。原本check_p02.py、check_times.py runはexit0。

初期固定立位5.17201962秒/5173sample、XYdrift0.000679344m、Zrange0.000250608m、最大水平速度0.000202421m/s、状態gap0.002531607秒。計算回廊の最小離隔0.010179635m。正入力0、要求/dispatch0、物理executorはprepare/discoveryだけ。有限12関節・odometer/IMU・readiness鮮度を実測。

monitor時計168sample、wall逆行0、mono非正増分0、最大相対step2.004μs、最大readiness age1.329ms、PCAP逆行0/79647packet・損失0。保存PCAPのSEDP endpoint GUID/型/TopicとDATA writer sequenceを照合しLowState24763件/LowCmd26640件、最大DATA間隔3.255ms/2.602msを識別。一意RTPS sequence数であり、application deserialize件数と混同しない。停止順はacceptance終了→adapter→monitor→recorder cooperative flush→controller launch INT clean→Simulator TERM143→capture exit0。forced0、process/UDP残留0。時刻同期・サービス・管理設定は不変。

証拠: evidence/L22/debug/p02-01-2bcf758d/、preflight/の原本検収stdout、L22_METRICS.json。P02 PASSはP04承認ではない。''',
'L23':'''総合報告・通常入口RECREATE_SIM.sh・再構築手順・Conda629 package/Python lock・依存台帳・native patch・manifest・portable/を用意。portableは受領3 ZIP/第三部ZIP、採用source、native脚本、第三部構築source/deb/patchを含み、venv/build/install/Windows DLL/GGUF本体・旧PASS statusを移植しない。固定GGUFは取得recipeで分離。新規別rootへのbootstrap・原本照合・パス再構成がLAYOUT_PREPARED/測定PASS数0で成立。N01実機上のビルド/性能検収は未実施。

正式P04はRoyの別途明示承認がなくBLOCKED、T01〜T03未実行。現地P01/P02 PASSとfreezeはあるが、N02 T01 PASS/T02 FAIL/T03 BLOCKED・ACT_01 PARTIAL_VALIDATED/A03 FAILを保持。再開はRoy承認範囲記録→現地前提/凍結/時計/回廊/停止経路再確認→T01から順次、異常で後続停止。原本正式入口の絶対パス・freeze参照とnative interpreterの整合は承認後の正式準備で再照合する。P04_READINESS.jsonと通常入口p04-readinessはBLOCKED/exit42。

既設第三部・受領原本・L18/L22 freezeを最終照合。今回の所有namespace process0、LLM port19677残留0。ENV-09の班承認/実担当統合、第七部、実機安全は別。GitHub/OneDrive公開、sudo、サービス/時刻設定変更、実機接続・探索・指令は行っていない。引渡しPASSと全機能合格を区別する。'''
}
for i in range(13,24):
    key=f'L{i}';status=states.get(key,{}).get('status','引渡し監査中')
    (ROOT/'reports'/(key+'_REPORT.md')).write_text(f'# {key} Native施工・検収\n\n更新: {now()}\n\n判定: **{status}**\n\n'+details[key]+'\n\n全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。\n')
readme=f'''# Recreate SIM 大学PC Native検収

更新: {now()}

L13〜L23の施工・実測・引渡しを実施。共通基盤、固定LLM、観測、非運動P01、静止P02はPASS。第四部閉ループはΔX0.499826mでFAIL、後続運動2件は中止。第五部は4場面連携成立、欠測DのLLMが140tokenで未完了のためFAIL。第六部正式P04はRoy承認待ちBLOCKED。全機能PASSとはしていない。

- [Loop一覧](LOOP_STATUS.md)、[再構築・操作](REBUILD_AND_OPERATE.md)、[正式P04前提](reports/P04_READINESS.json)
- 詳細はreports/L13_REPORT.md〜L23_REPORT.md、原始証拠はevidence/Lxx/、コマンド索引はevidence/commands.jsonl。
- 受領原本originals/、別Nativeコピーworkspaces/、互換差分patches/。既設第三部は読取り参照。
- N01再構築資産はportable/とportable/MANIFEST.sha256。GGUF本体は別取得、既存B venvを移植しない。

唯一の通常入口:

```bash
bash RECREATE_SIM.sh status
```

静止/非dispatch操作はREBUILD_AND_OPERATE.md参照。Go2未接続、実機探索・指令なし。第三部の旧2試行は新指示の開始基準ΔXで再評価PASS、再走行なし。ENV-09は班承認・実担当ノード統合の証拠が必要。
'''
(ROOT/'README.md').write_text(readme)
(ROOT/'REBUILD_AND_OPERATE.md').write_text(f'''# Native再構築と操作

更新: {now()}

このrootは再実行でログを上書きしない。過去の施工driverはfresh出力を前提とし、同じrootへ無条件に再実行しない。旧原本・旧PASSは保存し、新しい検証は新規trial IDを使う。

1. session.json、受領ZIP/RELEASE_MANIFEST/SOURCE_PROVENANCE、既設第三部manifestを照合。距離は新L13指示の開始基準world-X ΔX。旧絶対座標による失敗記録は歴史として保存する。
2. 既設第三部 `{STANDARD}` とread-only Conda `{str(__import__('ops').BASE)}`、旧Bへのvenv linkを参照。別PCはportable/README.mdと第三部再構築原本に従い新prefix/venvを作る。既存build/install/venvのコピーを再現手順にしない。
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
''')
print('Wrote 11 Loop reports, README and rebuild/operate guide.')
