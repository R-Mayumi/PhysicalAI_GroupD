# Recreate SIM 第四〜六部 Native施工・検収

**追加監査:** 通常入口・停止・異常HTTPの確認に不足があり、4つの不備を補修した。[追加監査と残件](RECREATE_SIM_20261215_AUDIT.md)を最新情報とする。以下の引渡しPASSは初回の判定記録で、事前記録と入口全体の完全性を保証するものではない。元の運動FAIL・P04 BLOCKEDは保全している。

更新: 2026-12-15 JST。入力は利用者指定の`Downloads/Recreate_SIM_20261213.zip`。Go2実機は未接続で、接続・探索・指令は行っていない。

**共通基盤・固定LLM・観測・非運動P01・静止P02は成立。第四部閉ループは距離不足、第五部の欠測時LLM応答は打切りとなった。第六部正式P04は別途Roy承認待ち。** 指示に従い施工・実測・原因調査・引渡しまで進め、失敗後の運動反復と判定基準の変更は行っていない。

作業先は`artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23`。受領原本は`originals/`、Native作業コピーは`workspaces/`、各Loopの報告は`reports/L13_REPORT.md`〜`L23_REPORT.md`、原始証拠は`evidence/Lxx/`に保存した。[詳細README（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/README.md)。

| Loop | 現地判定 | 結果 |
|---|---|---|
| L13 | PASS | 3 ZIP・原本151件・採用元133件・公開文書6件、既設第三部manifest一致。旧2試行を新指示の開始基準ΔXで再評価PASS。再走行なし |
| L14 | PASS | 契約19/19、DDSの2設定それぞれ5 Topic/10件、実ABIロード・EGL描画・隔離・回収 |
| L15 | PASS | 固定GGUF一致、指定commitのNative Vulkan実推論。Radeon840Mへ33/33layer、strict JSON応答7.40秒、thinkingなし、停止回収 |
| L16 | PASS | 第四部専用C++観測器を独立build、固定scene・実SDK状態受信・新鮮な有限観測、dispatch0 |
| L17 | PASS | 原本拒否6件/binding3件、mailbox正常/異常系、実LLMの拒否フロー、推論中停止・回収。既知L07-G04 FAILは維持 |
| L18 | **FAIL** | 初回の最終ΔX **0.499826 m**。下限0.50 mに未達。後続運動2件は中止、独立拒否試行は実施・回収 |
| L19 | PASS | 静止4場面・7専用ray・画像4枚、実ROS5件、World更新/0.6秒失効4回、欠測UNKNOWN、dispatch0 |
| L20 | **FAIL** | 4場面の観測→World→実LLM連携は成立。A〜Cは前進提案、Dは140tokenで`finish=length`となり未完了。補正・再試行・技能実行なし |
| L21 | PASS | 第六部の原本P01正常/3失敗系とA02 fixture群。原文/ID/QoS、実技能0・SUCCEEDED公開0、回収 |
| L22 | PASS | 原本P02 debug、静止5.17秒、鮮度/時計/回廊/正常終了、正入力・要求・dispatch0 |
| L23 | 引渡しPASS／正式P04 BLOCKED | 報告、通常入口、再構築手順、lock/source/patch、可搬資産とmanifestを作成。正式運動は未承認のため未実行 |

## 第四部の不合格

事前に独立3運動試行＋拒否1試行の回数を固定した。初回は実LLMが`FORWARD_050`を選び、原本ActionRequest、admission、固定`r1_drive.py`、実測Feedbackまで接続したが、技能が`FINAL X BELOW TARGET`でexit1となった。

| 実測 | 値 | 固定基準 |
|---|---:|---:|
| 最終移動量ΔX | **0.499826 m** | 0.50〜0.53 m |
| 最大横偏差 | 0.053512 m | 0.10 m以下 |
| 前進時間 | 4.520011 s | 8 s以下 |
| 終端1秒の最大水平速度 | 0.001222886 m/s | 0.01 m/s以下 |
| 実立位・物理停止 | 確認 | 必須 |
| 終端の状態gap | 0.001377669 s | 0.6 s以内 |

下限との差は**0.174 mm**。trace上は最大ΔX0.520318 mまで進み、到達判定後のneutral/stand移行を含む静定で約2.05 cm戻った。1試行だけでは制御・推定・数値積分・実行タイミングの根本原因を分離できない。小さい差でも固定基準ではFAILであり、閾値・gain・技能・sceneを変更していない。

ActionResultは`FAILED`、実LLMのFeedback判断は`WAIT`。`TASK_COMPLETE`は成立していない。指示に従い後続の運動trial-2/3をBLOCKEDとして中止し、合格までの再挑戦は行わなかった。独立の拒否試行は非dispatchで完了した。

第四部の既知制約L07-G04も維持する。自然言語の移動禁止と完了済みgoalの再入をproduction admissionが拒否できないことを非運動fixtureで確認した。今回の未達trialを「完了実測」として流用していない。[失敗分析（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/evidence/L18/failure-analysis-01/result.json)。

## 第五部の検証範囲

同一MuJoCo sessionの7方向測距と4画像を保存し、独立した幾何交点比較、5件のDetectionResult送受信、World State更新・失効・欠測を確認した。第四部plannerの採用SHAは第五部の依存台帳と一致し、古い施工文書commitの違いを実装版の違いと取り違えていない。

実LLMはA（全ray非交差）、B（中央反射0.425 m）、C（側方反射）で前進を提案した。未知の回廊を安全と推測する理由もrawのまま保存した。D（欠測）は固定140tokenで打切りとなり、正常なdecisionを得られなかった。原本evaluatorはexit0だが、Planner完了をassertしていないため、連携・測距・回収PASSと出力完了FAILを分けて報告する。

submit時の観測年齢は19.62〜48.08 ms。その後は原本どおり0.6秒で失効し、推論完了時に新鮮な観測として扱っていない。Guide・走行入口・技能は起動しておらず、自律回避や運動安全の合格を示す結果ではない。

## 第六部と承認条件

P01の正常fixture・discovery timeout・送信前失敗・応答timeoutは期待exit0/21/22/23。原本検収器とA02非運動fixture群も通った。SUCCEEDEDの公開と実技能dispatchはいずれも0。

P02は実固定立位5.172020秒・5173sample、水平ずれ0.000679344 m、高さ変動0.000250608 m、状態gap0.002531607秒。計算回廊の最小離隔0.010179635 m。時計逆行・PCAP逆行・packet損失0、readiness最大年齢1.329 ms。保存PCAPのSEDP/endpointとDATA sequenceからLowState24763件、LowCmd26640件を識別した。これは一意RTPS sequence数であり、別途applicationでdeserializeした件数とは区別する。所有processは所定順で正常回収した。

L23指示は「P04の別途明示承認がなければ運動はBLOCKED」と定めている。Royの承認は受領していないため、正式T01〜T03は未実行。N02のT01 PASS/T02 FAIL/T03 BLOCKED、ACT_01 PARTIAL_VALIDATED/A03総合FAILは保存し、現地P01/P02の成功で正式合格に置き換えていない。[P04再開条件（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/reports/P04_READINESS.json)。

## 構成・保全・引渡し

Ubuntu24.04.5、Conda Humble/Python3.10.13/ROS側NumPy1.26.4とSDK/MuJoCo側NumPy2.2.6を分離した。既存第三部・underlayは読取り参照し、Vulkan依存も独立prefixへ展開した。受領151ファイルは最終照合でも一致。Native差分13件はパス・Python ABI・所有process/出力配置・Wayland frame捕捉で、Prompt・Schema・技能・制御・gain・閾値は不変。llama.cppにはarchiveから親Git版を誤認しないためのbuild metadata差分を記録した。

GGUFは指定2,707,513,696 BとSHA `25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c`に一致。Native VulkanでRadeon840Mへ全33layerを載せ、2 GiBの専用VRAMと共有GTTを使用した。実LLMとSimulator/Guideの同時稼働を含む観測でMemAvailable最小5.32 GiB。外部推論APIやWindows DLLは使用していない。

通常入口は作業先の`RECREATE_SIM.sh`。`status`、`verify-assets`、ローカル`llm`、非dispatchの`cognitive`、静止`perception`、`p01`、`p02`、`stop`、`p04-readiness`を用意した。第四部の失敗後に運動を反復する入口は設けていない。[操作・再構築手順（ローカル）](/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/REBUILD_AND_OPERATE.md)。

`portable/`に受領ZIP、第三部ZIP、採用source、構築script/依存/patch、Conda629 package/Python lock、固定モデル取得recipeを保存した。新規別rootへの配置・原本照合・パス再構成を確認し、測定PASS数0を維持した。N01での実ビルド・ABI/GPU/性能検収は未実施。venv/build/install/Windows DLL/GGUF本体や旧PASS statusを可搬入力としてコピーしていない。

全試行の所有namespace processと推論port19677の残留は0。管理者操作、時刻/サービス変更、他者process停止、Go2への接続/探索/指令、GitHub push、OneDriveへの自動公開は行っていない。ENV-09の班承認・実担当ノード統合、第七部・実機安全は別課題として残る。
