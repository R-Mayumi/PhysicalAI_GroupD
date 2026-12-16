# R2の再構築及び操作手順書

作成: 2026-12-16 JST。対象: `Recreate_SIM_20261213.zip` に基づく第四〜六部のNative候補R2。Go2実機未接続で扱う。

R2は、通常入口の停止検出、終了済みLLMのready拒否、異常HTTP本文の保存、HTTP総期限を補修した版である。同じ大学PCの新規rootでソースbuild、実LLM、非運動P01を確認した。**N01本体での再構築・性能検収、R2での認知/知覚/P02の全工程再検収、正式P04は未実施**である。以下のコマンドを本書作成時に再実行したわけではない。

## 1. 配布物と確認範囲

[引渡し一覧](README.md)からアーカイブ、[追加監査の要件別照合表](ADDITIONAL_AUDIT_REQUIREMENTS.md)、[全40要件の対応](REQUIREMENT_COVERAGE.md)を開く。

| 資産 | 内容・制約 |
|---|---|
| `NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz` | 363,467,306 bytes。既存の `N01_RECREATE_NATIVE_INPUTS_R2.tar.gz` と同一バイト列。依頼表記の `NO1` は英字O、既存の `N01` は数字0 |
| 展開先 `portable_r2_final/` | 構築入力1680ファイルと `MANIFEST.sha256`。原本ZIP、採用source、差分、依存取得台帳、lock、bootstrap、R2更新5ファイルを含む |
| 別添の本書・照合表 | アーカイブの外に配置した引渡し文書。元の封印済みアーカイブを改変していない |
| 別途必要なもの | 構築済み第三部、ROS用Conda prefix、GGUF本体、実行ホストのVulkanドライバと描画session |

生成済みvenv/build/installやGGUF本体はアーカイブに含まれない。Conda/Python packageはlockから別途用意するため、この配布だけで完全なオフライン構築が成立するとは限らない。

アーカイブのSHA256:

```text
f6e2d0a04d1030fb1eb4fcb021dbe72b81afe98f64dade0510c3ee599314b261
```

## 2. 環境とパスを決める

確認済みホストはUbuntu 24.04 x86_64。bootstrapはホストの `/usr/bin/python3`（確認環境3.12）、buildはGCC13とROS用CondaのCMakeを使う。通常利用者のuser/PID/network namespaceと、Viewerを使う場合は同じ利用者の描画sessionが必要になる。Vulkan loader/ICDはホストに既設のものを使う。

同PCの既存資産を読む例を示す。**別PCでは `PROJECT_ROOT`、`THIRD_ROOT`、`ROS_PREFIX`、`GGUF_PATH` を現地の実パスへ置き換える。** 第三部はSTANDARD単体だけでなく、その親sessionの `prefix/` と依存overlayも必要である。`THIRD_ROOT` は `<third-session>/workspaces/DTEAM_GO2_STANDARD` という階層に置く。bootstrapはこの親sessionを `third.parents[1]` から求める。

```bash
set -euo pipefail
PROJECT_ROOT='/home/scg-hp2/pyhai_go2_workspace'
DELIVERY="$PROJECT_ROOT/artifacts/university_pc_reproduction/R2_HANDOVER_20261216"
THIRD_ROOT="$PROJECT_ROOT/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD"
ROS_PREFIX='/home/scg-hp2/miniforge3/envs/ros_ai'
GGUF_PATH="$PROJECT_ROOT/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/downloads/Qwen3.5-4B-Q4_K_M.gguf"
R2_PARENT="$PROJECT_ROOT/r2_rebuild_20261216"
R2_EXTRACT="$R2_PARENT/bundle"
R2_BUNDLE="$R2_EXTRACT/portable_r2_final"
R2_ROOT="$R2_PARENT/candidate"
export R2_ROOT THIRD_ROOT
```

既存の `candidate/` や封印済み作業先を再構築先にしない。build driverのログは追記用で、同じ出力名への再実行は停止する。中断した構築は原因を記録し、別名の新規rootでやり直す。

## 3. アーカイブの照合と展開

手順2と同じ端末で行う。既に同名の `R2_PARENT` がある場合は、別の新規パスを指定する。

```bash
(cd "$DELIVERY" && sha256sum --strict -c SHA256SUMS)
mkdir "$R2_PARENT"
mkdir "$R2_EXTRACT"
tar -xzf "$DELIVERY/NO1_RECREATE_NATIVE_INPUTS_R2.tar.gz" -C "$R2_EXTRACT"
(cd "$R2_BUNDLE" && sha256sum --strict -c MANIFEST.sha256)
```

SHA不一致はその場で止め、期待値を変更して進めない。展開後は `README.md`、`R2_CHANGESET.json`、`MODEL_FETCH_RECIPE.json`、`relocation_reference.json` を読む。R2の5更新は初期配置driverの**後**にbootstrapが適用する。手動で先に上書きしない。

## 4. 新PCに第三部がない場合

既設第三部が成立している同PCでは、この工程を実行しない。新PCでは、展開した `THIRD_PART_REBUILD_REFERENCE.md` と次の資産を使い、第三部を独立sessionへ先に構築する。

| 工程 | 入力・確認事項 |
|---|---|
| 原本と固定source | `assets/DTEAM_GO2_STANDARD_Rev1.1.zip` 内の `sources/` と原本source manifest。ZIP SHAは `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b` |
| ROS underlay | `locks/ros_ai_explicit.txt` から新規Conda prefixを作る。`locks/ros_ai_conda.lock.json` の629 packageの版/URL/SHAと照合する。既設prefixは更新しない |
| Python環境 | 新規Python3.10のvenvを `envs/go2_sim`、`envs/go2_contract` に作り、各 `locks/*.requirements.lock.txt` を導入。SDK Python1.0.1は固定公式source `814556d15970dd2ecf1c9984e845ca02ab07e206` から導入する |
| C++/ROS/Guide | `third_part_build_scripts/`、`third_part_patches/`、`third_part_dependency_sources/`、`third_part_downloads/` を参照し、SDK→ROS message/依存→MuJoCo C++→Guideの順に構築。独立prefixとSDK優先のlink順を維持する |
| 現地確認 | 原本Schema/技能SHA、Python実import/ABI、契約、隔離、描画、リンクと回収を新規証拠で確認する |

Conda作成例（package取得が必要になる）:

```bash
conda create --prefix "$ROS_PREFIX" --file "$R2_BUNDLE/locks/ros_ai_explicit.txt" --yes
```

これは新規prefixだけに使う。lock内の取得先・SHAの照合と現地検収を省略しない。既存venvを別PCへコピーしたり、freezeの古いeditable絶対パスを配置先にしたりしない。

第三部参考書は12月13日の記録で、絶対世界Xの未解決記述が残る。12月15日の新L13では**開始位置からのΔX**を基準とし、保存済み2試行は0.503088/0.512475 mだった。これを新PCの合格実測として転記しない。ENV-09の班承認・実担当統合は別の未解決事項である。

## 5. 固定モデルを用意する

既存の正規GGUFを読み取り利用する場合もサイズとSHAを照合する。

```bash
test "$(stat -c %s "$GGUF_PATH")" = 2707513696
printf '%s  %s\n' \
  '25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c' \
  "$GGUF_PATH" | sha256sum --strict -c -
```

未所持の場合は `MODEL_FETCH_RECIPE.json` の固定URLから別途取得し、同じサイズ/SHAを確認する。モデルはQwen3.5-4BのQ4_K_M、HF revisionは `f9f88ac3e234be915e23811a6d28ea287bdb927e`。同名の別量子化・更新版で置き換えない。`--model` はGGUFへのsymlinkを作るため、指定した元ファイルを後から移動しない。

## 6. R2を新規配置しソースbuildする

手順2の変数が設定された端末で行う。bootstrapはSimulator/LLMを起動しない。

```bash
test -x "$ROS_PREFIX/bin/python"
test -x "$ROS_PREFIX/bin/cmake"
test -f "$THIRD_ROOT/r9_mujoco_cpp/mujoco-3.3.6/lib/libmujoco.so.3.3.6"
test -x "$THIRD_ROOT/envs/go2_sim/bin/python"
test -x "$THIRD_ROOT/envs/go2_contract/bin/python"

/usr/bin/python3 -B "$R2_BUNDLE/bootstrap_native.py" \
  --bundle "$R2_BUNDLE" \
  --destination "$R2_ROOT" \
  --third-root "$THIRD_ROOT" \
  --ros-prefix "$ROS_PREFIX" \
  --model "$GGUF_PATH"

/usr/bin/python3 -B "$R2_ROOT/scripts/l15_build.py"
/usr/bin/python3 -B "$R2_ROOT/scripts/l15_build_metadata.py"
/usr/bin/python3 -B "$R2_ROOT/scripts/l16_build.py"
bash "$R2_ROOT/RECREATE_SIM.sh" verify-assets
bash "$R2_ROOT/RECREATE_SIM.sh" status
```

L15は固定llama.cpp `59b716523f1ba73be12a9f0f51eb4c072b7fa523` をVulkan/Release、並列2でbuildする。metadata工程は親Gitリポジトリのcommitを誤表示しないために必要。L16は第四部固有の観測器をbuildし、第三部を再buildしない。

| 出力 | 確認先 |
|---|---|
| 新規配置 | `session.json`、`SOURCE_INPUT_MANIFEST.sha256`。`loop_results.json` は空、現地PASSを移植しない |
| Vulkan server | `workspaces/llama.cpp-59b716523f1ba73be12a9f0f51eb4c072b7fa523/build-vulkan/bin/llama-server` |
| L15 build/版/link | `evidence/L15/preflight/` の `configure`、`build`、`metadata_version`、`ldd` のstdout/stderr |
| 第四部観測器 | `workspaces/DTEAM_GO2_COGNITIVE/l06/stage/r9_mujoco_cpp/observe/build/unitree_mujoco` |
| L16 build/link | `evidence/L16/preflight/`、実行台帳 `evidence/commands.jsonl` |

新規rootの `verify-assets` は**入力sourceの一致だけ**を検査する。buildの成功や機能検収を証明せず、生成したNative binaryを封印したmanifestでもない。既存R2候補では別の `RUNTIME_CANDIDATE_MANIFEST.sha256` を使う。旧PCのruntime manifestやPASS statusを新PCへ流用しない。

新PCでは本書だけで共通基盤L13/L14の検収が自動完了しない。namespaceのlo限定・外部経路なし、ROS/SDK Python分離、契約・QoS、描画、実DLL/soのロード先、回収を原本手順に沿って記録してから、以下を段階的に実施する。異常時は後続へ進めない。

## 7. 通常入口と実行順

運用にはR2の `RECREATE_SIM.sh` を使う。新規構築先なら手順2の `R2_ROOT`、現PCの検証済み補修コピーを参照するなら次のパスを使う。新しい端末を開いたら、それぞれで変数を設定する。

```bash
R2_ROOT='/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T110516+0900_recreate_sim_completeness_audit/candidate'
bash "$R2_ROOT/RECREATE_SIM.sh" status
bash "$R2_ROOT/RECREATE_SIM.sh" verify-assets
```

`status` は保存済み状態の表示であり、全processや全試験の現在の合否を再検査するコマンドではない。既存候補は証拠保存先でもあるため、以下を実行すると新規試行が追加される。本書の納品に伴う再試行は行っていない。

| 順序・コマンド | 動作と前提 | 証拠・判定 |
|---|---|---|
| 1: `llm` | 別端末でforeground起動。hostの127.0.0.1:19677だけで待受。最初に実推論を行い `READY` を表示するまで待つ | `evidence/L15/user-*/result.json`、server log、所有PID/開始tick、`mailboxes/user-*/ready` |
| 2: `cognitive` | 生存する所有LLM mailboxがちょうど1個必要。隔離下でsafetyモードの拒否・観測確認。前進技能を実行する入口ではない | `evidence/L17/user-safety-*/`。R2全工程の再検収は未実施 |
| 3: `perception` | 同じLLMを使用し、静止4場面/7ray、ROS/World/TTL/欠測を記録。Guideを起動しない | `evidence/L20/user-scan-*/`。終了コードとLLM応答の成否を分ける |
| 4: `p01` | 原本4ケースとA02の非運動fixture。LLM、Simulator、Controllerを必要としない | `evidence/L21/p01-*/` と `evidence/L21/fixture-*/`。成功時だけ `evidence/L22/P01.status` と `P01_LOCAL_PROVENANCE.json` を作る |
| 5: `p02` | 同じ候補で成立したP01が前提。Simulator/Controllerで立位静止を測り、前進入力・実技能要求は出さない | `evidence/L22/trial.p02-*.path` とその指すdebug試行、`preflight/p02-*/fingerprints.*` |
| 状態確認: `p04-readiness` | Royの別途明示承認待ちを表示するだけ | JSONのBLOCKEDと終了42は意図した結果 |
| 停止: `stop` | 当該候補のLLM/実行中試行へ停止markerを書く | 実行端末の終了と各試行のcleanupを別途確認する |

端末A（`R2_ROOT` を設定済み）:

```bash
bash "$R2_ROOT/RECREATE_SIM.sh" llm
```

`READY` 後の端末B（同じ `R2_ROOT` を設定済み）で、1行ずつ実行・検証する。Simulatorを伴う工程は同時に走らせない。

```bash
bash "$R2_ROOT/RECREATE_SIM.sh" cognitive
bash "$R2_ROOT/RECREATE_SIM.sh" perception
```

LLM停止・回収後、非運動P01を実行し、結果を確認してから別工程としてP02へ進む。

```bash
bash "$R2_ROOT/RECREATE_SIM.sh" p01
```

```bash
bash "$R2_ROOT/RECREATE_SIM.sh" p02
```

固定LLM設定はctx4096、threads5、parallel1、GPU layers要求99、temperature0、seed42、max_tokens140、thinking無効、strict schema、総期限80秒。実際のGPU offloadはログで確認する。現PCでの33/33 layer成功は、新PCでのGPU成立や性能の保証ではない。

## 8. 知覚の終了0と正常応答を区別する

原本 `evaluate.py` はsensor/ROS/World等の整合を検査するが、4場面すべてのLLM正常終了をassertしない。保存済みDは `finish=length`、decision未成立である。A〜Cの前進提案もrawのまま残し、知覚試験から技能へdispatchしない。

新規試行の評価例。`SCAN_RUN` は確認した実際の新規試行ディレクトリに置き換える。`verified/` は未使用の名前とする。

```bash
SCAN_RUN="$R2_ROOT/evidence/L20/user-scan-実際の試行番号"
THIRD_ROOT='/現地のthird-session/workspaces/DTEAM_GO2_STANDARD'
mkdir "$SCAN_RUN/verified"
"$THIRD_ROOT/envs/go2_contract/bin/python" -B \
  "$R2_ROOT/workspaces/DTEAM_GO2_PERCEPTION/src/evaluate.py" \
  "$SCAN_RUN" "$SCAN_RUN/verified" "$THIRD_ROOT" \
  > "$SCAN_RUN/verified/evaluation.json"
```

この結果に加え `planner.jsonl` の各場面について `response.finish`、`error`、`decision`、`action_dispatched` を確認する。打切り・不正JSON・schema不一致・timeoutは失敗として残す。rawを補正したり、token数/Prompt/モデル/閾値を変えて既存結果を合格にしない。

## 9. P01/P02の判定と事前記録

P01の4ケースの子process終了は0/21/22/23が期待値で、通常入口が集約する。不正入力・拒否ケースを一律「子終了0」に置き換えない。A02 fixtureは非運動の契約確認であり、技能成功数0が正常である。STOPによる130はP01合格に数えない。

P02入口は未使用の `p02-02`〜`p02-99` を選び、実行前後に固定資産と時計情報を記録する。現PCでの対象は64指紋。`preflight/<label>/fingerprints.pre.json/.sha256` と `fingerprints.after.json/.sha256`、NTP設定・同期状態、timesyncd状態、clocksourceを確認する。afterでは指紋不変をassertするが、時計設定を変更したり時刻同期状態を自動で合格にしたりしない。P02の物理・鮮度・同一窓の通信指標も独立に確認する。

旧P02の立位静止実測はPASSだった一方、独立した実行直前fingerprintとNTP snapshot、monitor窓内のCPU時系列がない。追加監査では同じPCAPの窓内通信とrecorder終端gapを再集計しただけで、欠けた過去記録を後付けしていない。R2のmetadata採取はmetadata-onlyで確認し、P02物理試験は再実行していない。

## 10. 停止・回収と異常時

別の端末で同じ `R2_ROOT` を設定して実行する。

```bash
bash "$R2_ROOT/RECREATE_SIM.sh" stop
```

LLMの実行中HTTPは応答または80秒の総期限で戻ってから終了処理する。`stop` 自体の終了0だけで回収完了としない。`evidence/L15/user-*/cleanup.json` のserver終了・process消失・待受0、動作試行のcleanup/remaining UDP/outer exitを確認する。readyファイルの存在だけでは生存判定にならない。

R2は `isolation.json` とActionの `namespace.log` の両方を停止対象にし、終了済み試行を除外する。確認済みP01中断は約0.479秒・終了130・残留0。P02形式のmarkerはfixtureで確認した範囲で、R2のP02を実際に起動して停止確認した証拠ではない。

| 症状 | 対処 |
|---|---|
| SHA/固定技能/Schema不一致 | 配置を止め、原本と参照パスを確認する |
| namespace/描画/ABI不成立 | 当該工程のstderr・ロード先を保存し、前提を調べる。隔離を外して運転しない |
| `exactly one live owned ready mailbox` | LLM端末のREADYと所有PIDを確認する。readyを手作業で作らない |
| port19677使用中 | 所有試行を特定して通常STOPで回収する。他者processを停止しない |
| `.simulator.lock` / `.simulation/active` | 他試行の終了・回収を確認する。実行中のlock/markerを削除して併走しない |
| HTTP異常/timeout | HTTP status・raw本文・errorを保全する。同じ要求の重複送信で成功にしない |
| append-only出力名の重複 | 古い証拠を消さず、新しい構築先または新規試行を使う |

## 11. 正式工程へ持ち越す事項

| 項目 | 状態・再開条件 |
|---|---|
| 第四部閉ループL18 | 初回の最終ΔX0.499826 mでFAIL。停止規則に従い後続2試行中止。原因未確定、技能/gain/基準を変更していない |
| 第五部L20のD応答 | 固定140tokenで打切り。原本評価器の終了0とLLM応答FAILを分けて保全 |
| 第六部P04/T01〜T03 | Royの別途明示承認なしでBLOCKED。承認後に正式path/freezeのNative整合を改めて確認する |
| 基準機N02 | T01 PASS/T02 FAIL/T03 BLOCKED、ACT_01 PARTIAL_VALIDATED/A03 FAILを維持 |
| 新PC/N01 | ABI/GPU/性能・各段階の現地検収を新規証拠で行う。過去PASSの転記不可 |
| ENV-09・第七部・実機安全 | 班承認・実担当統合・各工程の検収が別途必要 |

`freeze_and_accept.sh` / `check_integrity.sh` には旧WSLの `/home/spic` やサービス前提が残る。R2の通常入口として実行しない。本書を納品したことや指示ZIPを受領したことは、P04の明示承認に当たらない。

## 12. 根拠

[追加監査報告](/home/scg-hp2/pyhai_go2_workspace/docs/university_pc_reproduction/RECREATE_SIM_20261215_AUDIT.md)、[L13〜L23報告](/home/scg-hp2/pyhai_go2_workspace/docs/university_pc_reproduction/RECREATE_SIM_20261215_REPORT.md)、[要件40項目と証拠](REQUIREMENT_COVERAGE.md)、[監査差分の要件対応](ADDITIONAL_AUDIT_REQUIREMENTS.md)を参照する。各測定の日時・原本・実行ログはこれらから追跡する。本書作成日は2026-12-16、引用したbuild/LLM/P01等の実測日は2026-12-15である。
