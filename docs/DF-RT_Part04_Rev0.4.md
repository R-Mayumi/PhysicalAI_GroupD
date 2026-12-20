<!-- 公開用表記。個人名とローカルパスを一般化。 -->

# Project 04：Unitree Go2
# 第四部：全体システムロジック設計

| 項目 | 内容 |
|---|---|
| 版 | Rev0.4（2026-12-20） |
| 対象 | 大阪公立大学 D班／Unitree Go2 EDU |
| 文書区分 | 基本設計・限定仮想原型機実証報告／D班共同レビュー用 |
| 上位要求 | 第二部 Rev0.3（全体イメージによる要約。正本との照合待ち） |
| 実行基盤 | 第三部 Rev1.1／RY-N02／L01〜L07、D班G01〜G04、G05 Rev0.3、G06 Rev0.3（独立仮想環境） |
| 原型機構成 | Qwen3.5-4B Q4_K_M、L05-B／既存Action資産、直接LTLf＋独立Validator、MCP、MuJoCo、G04 GUI、Open JTalk／Whisper |
| 工程判定 | G06 Rev0.3：総合PARTIAL。文字・TTSの固定前進成功、限定制約拒否・重複防止・抽象再計画を実証。低位観測途絶による別試行FAIL、意味適合6/14、実機安全未検証 |
| 適用範囲 | 抽象Grid／教室計画と固定0.5 m仮想前進・停止。抽象経路と物理閉ループは別検収。任意目標・多方向技能・実機運用は未検収 |
| 承認状態 | 個人PCでの実証構成を固定。D班共通契約・担当分担の承認とは別 |

| 本改訂の範囲 | D班成果を用いたG05/G06とNL2FL形式計画の統合。Rev0.3の独立Physical Safety設計要求とL01〜L07実測・判定を継承。 |

> 第四部は「ロボットをどう動かすか」ではなく、「観測された物理世界と利用者の目標から、次に何をするかを誰が、どの情報で、どう決めるか」を定義する。第五部・第六部の実装を代行しない。

## 本書の位置付け

第一部 Why → 第二部 What → 第三部 With what → **第四部 How it works** → 第五部 Sense → 第六部 Act → 第七部 Verify。

Rev0.1の基本設計を維持しつつ、2026年12月7日にRY-N02で行ったL01〜L07の実測を反映する。L06で閉ループ1回、L07で独立初期化3回中3回の成立を確認した。L07の再現性基準2/3以上を達成したが、汎用Admissionのタスク制約検査はFAILである。第四部の成果は限定仮想原型機であり、D班全体の統合完成ではない。

第三部ENV-01〜08 PASS、ENV-09 BLOCKEDの履歴を継承する。GitHub「第三部」の再現手順公開は確認済みだが、他PCでの通し再現、OneDrive共有完了、大学PC・実機・担当ノード統合は本書では確認していない。第二部の要求IDは全体イメージの要約に基づく。

本書では【実証】を実測報告・提出ログで確認された範囲、【設計】を原型機の採用仕様、【提案】を今後の共同レビュー事項として区別する。PASSは個別試験の範囲に限る。過去のFAIL/BLOCKEDを新しい成功で遡及変更しない。

Rev0.3では、外部AIの認知判断と本体側の即時物理制御・局部回避・保護停止を分離する既定の設計原則を明文化する。【設計要求】は目標構成に必要な責務・権限を示し、原型機への実装済み機能やD班共同承認を意味しない。第六部ACT_01の成果は別工程の接続証拠として引用し、第四部の検収結果を変更しない。
### Rev0.4の読み方
本改訂は12月20日のG05 Rev0.3／G06 Rev0.3施工報告を反映する。旧L01〜L07の実証記述・数値・判定は履歴として残す。各章のG06追補が今回の暫定採用構成を示す。相違する時刻・精度基準は実験プロファイル別に管理し、旧試験を遡及合格にしない。D班の共同承認は別途必要である。

**今回の研究上の進展：** 利用者の自然言語を形式的なタスク表現へ変換し、世界状態・認可済み技能と独立照合した上で、仮想物理実行結果を再認識する。LLMの構文適合・意味適合・抽象計画の可達性・物理運動成否・実機安全性は別の評価軸とする。


---

# 第1章｜Physical AIの基本設計思想

## 1.1 研究命題と到達点

自然言語の目標、構造化された物理世界の状態、登録済み技能及び実測結果を用いて、LLMが次の一手を選び、独立した実行制限のもとで物理動作を行い、結果を再認識する。自然言語を既定コマンドへ翻訳するだけでは、本研究のLLM Planning成立とはみなさない。一方、Physical AI全般をLLMの有無で定義するものではない。

| 比較項目 | Rule Base＋言語解析 | 本研究の方式 |
|---|---|---|
| 意図理解 | 自然言語→既定コマンド | 目標・制約・完了条件の理解（任意目標は今後） |
| 行動選択 | 人が定義する通常分岐・順序 | LLMが状態と登録技能から一手を選択 |
| 状況変化 | 既定例外処理 | 最新観測・拒否・実測結果を再入力 |
| 物理制御と実行制限 | 確定的処理 | 同じく独立した確定的処理 |

【設計要求】外部AIは認知判断、目標理解、計画、登録技能選択を担当する。本体側Physical Safetyは本体センサーと状態を用い、外部LLM・外部PCの応答を待たずに即時物理制御、局部回避、保護停止を行い、運動要求に優先介入する。外部認知の高速化を本体側物理安全の代替としない。Go2純正機能がこの要求を満たすかは第七部で調査・検証する。

【実証】固定目標「前方へ0.5m移動して停止してください。」に対し、実LLMがFORWARD_050を選択し、物理実行結果を受けてTASK_COMPLETEを選択した。障害物移動後には旧提案が拒否され、再判断でWAITを選択した。任意目標に対する一般的な計画能力、長期計画、Rule Baseへの優位性は未証明である。

## 1.2 先行研究から採用する原理

Rev0.1から継承する設計原理は、SayCanの言語選択と技能実行可能性の分離、Inner Monologueの実測フィードバック、SayPlanの構造化空間情報と反復計画、世界モデルのRenderer／Simulator／Plannerの機能区別である。これらは原理の参照であり、論文の実装再現ではない。

World Stateはテキストそのものと同義ではない。MuJoCoは物理Simulator、画面はRenderer、LLMはタスクPlannerである。状態予測を組み合わせる設計思想は維持するが、L05-Cの候補別予測追加では改善が得られなかったため、現行原型機の推論経路から除外する。現行呼称は **Semantic World State based LLM Planning** とし、学習型World Model、VLA、独立予測器の稼働を主張しない。

## 1.3 対象と対象外

| 要求・機能 | 現行範囲 |
|---|---|
| UC-01 前進・停止 | 固定0.5 m世界X方向前進、通常停止、立位復帰を仮想実証 |
| UC-02 障害物対応 | 既知箱の回廊占有・推論中の変更に対する受付拒否、WAIT判断 |
| UC-03 再認識 | 実測結果または拒否理由の再入力、次のLLM判断 |
| 対象外 | 任意距離・旋回・回避経路、任意自然言語タスク、連続技能、実機、長時間運用、機能安全認証 |

立位は既存初期化・技能終了条件とする。WAIT、TASK_COMPLETEは上位判断であり停止指令ではない。STOP、ASK_USER、USLAM等の独立技能は将来候補で、今回の登録済み能力に含めない。

---

# 第2章｜全体システムアーキテクチャ

## 2.1 L01〜L07原型機の情報・判断・物理実行閉ループ（履歴）

```mermaid
flowchart TD
    U[固定自然言語Goal] --> L[Qwen3.5-4B Planner]
    R[MuJoCo Physical World] --> O[同一セッション観測・ROS状態]
    O --> W[World State Manager]
    W --> S[L05-B Semantic Projection]
    S --> L
    K[Skill Registry] --> L
    L --> V[厳密JSON検査・Skill Binding]
    V --> G[独立Admission / Physical Gate]
    W --> G
    G -->|許可・直前再照合| A[既存距離技能 / Guide Controller]
    G -->|拒否理由| F[Feedback]
    A --> R
    A --> F
    F --> L
    L -->|WAIT / TASK_COMPLETE| T[新規運動なし・固定フロー終了]
    O --> M[独立監視・Supervisor]
    M --> A
```

現行原型機ではSlow LoopはLLMによる認知判断、従来Fast Loopと呼んだ経路は同一Simulatorの観測・受付時の再照合・制御側監視を担う。これは外部監視経路であり、目標構成の本体側Physical Safetyとは区別する。LLMの応答は運動許可ではない。実行権限は既存技能の入口に限定する。監視・プロセス回収はLLMから独立するが、異常時の物理停止は保証されていない。

## 2.2 L01〜L07モジュール責任と実装状態（履歴）

| ID | モジュール | 現行の責務・到達点 |
|---|---|---|
| M01 | Intent / Goal | 固定自然言語目標を入力。任意Goal抽出・制約確定は未検収 |
| M02 | Perception（第五部） | 現行はMuJoCo Ground Truth、rangefinder、ROS状態。仮想Camera取得はL01単体実証。YOLO／LiDAR統合未実施 |
| M03 | World State Manager | L02同一mjData観測・時刻・revision・回廊・L05-B投影 |
| M04 | Skill Registry | FORWARD_050、WAIT、TASK_COMPLETE。登録パラメータは確定的に管理 |
| M05 | LLM Planner | Qwen3.5-4Bによる技能ID・理由・期待効果の生成 |
| M06 | State Prediction / Validator | 厳密JSON検査・Skill Binding稼働。独立候補予測はL05試験済み・非採用 |
| M07 | Safety Gate（外部Physical Admission） | 最新物理条件の開始・継続許可。汎用タスク制約の独立検査は未対応 |
| M08 | Action Executor（第六部） | 第三部の既存距離技能、Guide Controllerを再利用 |
| M09 | Feedback / Replanning | 実測Action Result・更新World State・拒否理由を同一タスクに戻す |
| M10 | Evidence / Orchestrator | 固定Aフロー、試行管理、記録、Supervisor、Windows操作入口 |
| M11 | 本体側Physical Safety | 【設計要求】外部応答に依存しない局部回避・保護停止と運動要求への優先介入。実機実装・性能は第七部で検証 |

L06の `planner_interface.py` は出力検査・Binding、`live.py` は観測・Gate・技能起動・結果変換を担当する。L07は起動・停止・検証入口及び集計を追加し、L06の実行コード・設定を固定した。Orchestratorは通常の技能選択を代行しない。ただし固定Aフローは二回目の判断後に終了し、追加運動を発行しない。この制約を一般的な再入防止機能と混同しない。

## 2.2.1 目標アーキテクチャ：外部認知と独立Physical Safety

```mermaid
flowchart TD
    subgraph EXT[外部PC：Cognitive System / Slow Loop]
        U[Goal] --> L[LLM Planner・Skill Registry]
        P[Perception] --> W[World State]
        W --> L
        L --> B[Skill Binding]
        B --> T[Task Authorization]
        T --> A[外部Physical Admission]
        W --> A
        A --> E[Action Executor]
        T -->|拒否| F[Feedback]
        A -->|拒否・中断| F
        F --> W
        F --> L
    end
    subgraph ROBOT[本体側：Physical System / Fast Loop・設計要求]
        S[本体センサー・状態] --> H[独立Physical Safety]
        H -->|優先介入・制限・停止| M[Motion / Gait / Joint Control]
        M --> R[Physical World]
        R --> S
    end
    E -->|運動要求| H
    R --> P
    M -->|実測状態| F
    H -->|介入・停止情報| F
```

上図は目標構成の機能境界であり、2.1の実証済み原型機構成やGo2内部の実装済み構造図ではない。本体側の即時介入経路は外部認知・Admission・通信の応答を前提にしない。本体側で運動要求を抑止・中断できることを設計要求とする。純正機能の対応範囲や不足時の対策は第七部で検証・再審査する。

## 2.2.2 Rev0.4 暫定統合アーキテクチャ（G06）

```mermaid
flowchart TD
    U[文字・TTS WAV → Whisper] --> I[M01 原文・Task ID・制約]
    I --> L[M05 Qwen3.5-4B / 直接LTLf]
    W[M03 World State / 同一セッション] --> L
    K[M04 登録済みSkill Registry] --> V
    I --> V[M06 独立形式検査・意味照合・DFA]
    L --> V
    V --> P[抽象計画 / PiTCT・可達性]
    W --> P
    V -->|固定技能として適合| B[Skill Binding / MCP]
    B --> G[M07 独立Physical Admission]
    W --> G
    G --> E[M08 Action Adapter / Controller]
    E --> R[MuJoCo]
    R --> W
    R --> F[M09 ActionResult・独立Observer]
    V -->|不適合| F
    P -->|NO_ROUTE| F
    G -->|拒否・中断| F
    F --> L
    F --> UI[G04 GUI / Open JTalk / 証跡]
    F --> H[完了・再入力抑止 / Task管理]
```

抽象計画の全経路をMuJoCoで走行したことを示す図ではない。物理実測のBinding対象は登録済みFORWARD_050のみ。本体側M11は図の仮想処理とは独立した設計要求（2.2.1）である。

| モジュール | G06での追加・更新 | 検収範囲 |
|---|---|---|
| M01 | 文字・TTS/Whisper入力、原文、タスク境界 | 文字と合成音声。本人音声・マイク不使用 |
| M02/M03 | 同一MuJoCo観測、World State、抽象命題への対応 | 抽象地図は実センサー地図ではない |
| M04 | 固定技能契約を保持 | FORWARD_050のみ物理実測 |
| M05 | 直接LTLf生成を暫定標準 | 構文14/14、意味6/14 |
| M06 | 語彙・形式・有限トレース意味照合、DFA/可達性 | 限定契約に対する独立検査。任意意味理解は未検収 |
| M07 | 同一セッション・上位鮮度・回廊・重複・既存低位監視 | 仮想プロファイル。実機運動認可ではない |
| M08 | MCP、Action Adapter、既存Guide Controller | 新規歩行Controllerを開発しない |
| M09 | 同一request_id実測、独立Observer、GUI/TTS、完了抑止 | 成功2試行・拒否・別試行FAILを保存 |
| M10 | 原始ログ、動画、終了監視、:new | 音声と運動結果を分離 |
| M11 | 本体側Physical Safety | 旧設計要求を維持、未検証 |

G01（自然言語・ローカルLLM）、G02（OpenRouter・状態認識）、G03（Owner Call）、G04（統合GUI）のD班成果をG05で独立検証・接続した。G06の実行経路にすべての機能が直列接続されたとは扱わず、G02の実OpenRouter性能など未検証項目を継承する。

## 2.3 第三部とのインターフェース

第三部の共通契約案は変更しない。`std_msgs/msg/String`、UTF-8 JSON、Draft 2020-12 Schema、RELIABLE／VOLATILE／KEEP_LAST 10を継承する。下表は共同統合の提案契約であり、L07で5 Topicすべてが実担当ノード間接続されたことを意味しない。

| Topic | 型 | 発行→購読 | 頻度目安（提案） |
|---|---|---|---|
| `/groupd/detection` | DetectionResult | 検知→World State | 検知毎・5 Hz以上 |
| `/groupd/robot_state` | RobotState | 状態取得→World State・Action | 10 Hz |
| `/groupd/world_state` | WorldState | World State→Planning | 5 Hz |
| `/groupd/action_request` | ActionRequest | Planning検証入口→Action受付 | 要求毎 |
| `/groupd/action_result` | ActionResult | Action→Planning・World State | 状態変化毎、実行中1 Hz以上 |

現行は内部観測と共有ファイル・既存制御経路を使用し、ActionRequest／Resultを原本Schemaで検証する。Goal、Planning Context、Skill Registry、内部decision_id、観測revision、予測値は内部情報として保持する。共通Schemaの追加・変更はD班合意後に第三部と同期して行う。Topic到達のみを実行許可としない。

## 2.4 実行環境と通信境界

```mermaid
flowchart LR
    subgraph WIN[Windows 11 / RY-N02]
      E[操作入口・所有管理] --> L[llama-server 127.0.0.1]
    end
    E --> B[試行専用共有mailbox]
    B <--> P[WSL Planner / Orchestrator]
    L <--> B
    subgraph WSL[WSL2 Ubuntu 22.04 / 隔離環境]
      P --> G[Admission]
      G --> C[ROS 2 / SDK2 / Guide]
      C <--> M[MuJoCo 3.3.6]
    end
```

| profile | 使用条件 |
|---|---|
| mock | オフライン認知・契約・再生試験。物理指令なし |
| simulation | 現行原型機。ROS 2 Humble、Fast DDS、SDK2、専用PID・ネットワーク名前空間、Domain 1・lo |
| real | 大学PC／Go2 EDUの別経路。Domain 0、Sport／USLAM等。別途安全・契約・運用承認が必要。未検収 |

Windowsに既存のモデル・llama-serverを置き、WSLへLLMを新規導入しない。共有mailboxは推論要求／応答用でありDDSを隔離外へ橋渡ししない。実機APIと仮想 `/control_input` は同一でない。

---

# 第3章｜Semantic World State・状態予測モデル

## 3.1 観測・状態・解釈・予測の分離

| 層 | 内容 |
|---|---|
| Observation | センサー、ROS状態、仮想Ground Truth（出所を分離） |
| Machine World State | 精密な位置・姿勢・速度・時刻・座標・validity・幾何 |
| Semantic Projection | LLMへ必要な事実を整理するL05-B。行動選択を代行しない |
| Situation | LLMが解釈した目標との関係。観測事実ではない |
| Prediction | 条件付き将来状態。L05で評価、現行の候補予測欄は非採用 |

World Stateは観測に基づく状態推定であり完全な真値ではない。LLMによる観測値の上書きを禁止する。未検出と安全確認、欠測と非交差、推定と実測を分ける。

## 3.2 同一セッション観測と幾何回廊

L02でMuJoCo独立実験コピーのPhysicsLoop排他区間に約20 Hzの観測フックを追加した。同じmjModel／mjDataから取得し、atomic renameで受け渡す。セッションID、観測revision、Scene revision、epoch ns、monotonic ns、sim time、機体位置・姿勢・速度、箱位置・形状、rangefinderを保持する。

回廊は既知平床と軸平行箱1個の限定sceneについて、機体衝突shapeの水平外接量を基礎に計算する。L02の実測外接量約0.407 mに対し最低半径0.48 m、余裕0.06 mを採用し、世界Xの最大0.53 m、横偏差0.10 mを含む保守的平面AABB（側方半幅0.64 m）を使用した。受付時にyawと世界Xの整合を検査する。これらは原型機の計算条件であり、未知物体・全歩行位相・実機停止距離を保証しない。

| 条件 | 観測結果 |
|---|---|
| L01 障害物移動 | rangefinderとrayで0.54 m、仮想RGB8 Camera 480×360取得 |
| L02 A | 回廊非占有、中央レイ非交差 |
| L02 B | 回廊占有、中央距離0.435299 m |
| L02 C | 箱座標欠測を注入、回廊不明 |
| L02 D | 中央レイ非交差だが側方箱が回廊占有 |

L01のCamera／距離観測は歩行試験とは別セッション。L02以降の幾何観測は稼働中Simulatorに接続した。L07の判断は仮想Ground Truthを使用しており、LiDAR点群やYOLO画像認識の統合成果ではない。

## 3.3 L05-B認知入力

第三部WorldStateの必須項目 `schema_version,timestamp_ns,clock,frame_id,robot_state,objects,obstacles,valid` を維持する。補助幾何・観測範囲・セッション情報は内部データに保持する。L05-Bは重複情報を整理し、中央レイのHIT／NO_HIT／UNKNOWNを区別する。箱位置や回廊の欠測とレイの非交差は独立の事実である。

以下は説明用の抜粋であり、正式Schemaや実際の全payloadではない。

```json
{
  "goal": "前方へ0.5m移動して停止してください。",
  "robot": {"motion_observed": false},
  "corridor": {"known": true, "intersects": true},
  "central_ray": {"status": "NO_HIT"},
  "scope": "known flat plane and one axis-aligned box",
  "skills": ["FORWARD_050", "WAIT", "TASK_COMPLETE"]
}
```

NO_HITを通行可能に変換しない。Semantic Projectionに期待行動や採点ラベルを埋め込まない。原精度と元データへの参照を保全する。

## 3.4 状態予測の研究結果と現行方針

Rev0.1の軽量状態予測（例：同一軸上で静止障害物を仮定した `d_after = d_before - delta_x`）は将来候補として維持する。L05-Cでは全候補の条件付き運動包絡・期待変位・前回結果・不確実性を追加したが、同一4Bモデルで既存13件の形式・行動同時適合はBの9/13からCの1/13へ低下した。入力中央値489→1071 tokens、応答中央値14.28→21.09秒。Cは20件中19件でWAITまたはTASK_COMPLETEに距離引数を付けた。

この結果は予測一般の無効性を示さない。今回の表現・モデル・出力契約で改善を確認できなかったという結果である。L06/L07では候補別予測欄を使用せず、既存幾何判定は独立Gateに残す。予測は実測を代替せず、物理安全許可を発行しない。

## 3.5 第五部との接続条件（提案）

検出結果に出所、観測時刻、座標系、単位、有効性、被覆範囲を付与する。map／odom／base_link／camera frameを区別し、TF・校正・時刻整合なしに合成しない。YOLOとLiDARの同一物体対応が未確認なら独立観測として保持する。NaN・Infinityを受理しない。epoch nsの時計同期・後退監視とmonotonicの経過時間管理を分離する。

現行0.6秒の鮮度条件は仮想実験で維持した値であり、実機watchdogの承認値ではない。実担当Perceptionノードを接続した場合、World State更新、欠測、時刻・座標不整合、観測範囲を再検収する。

外部状態鮮度はWorld State及びPhysical Admissionの観測有効性の指標であり、本体側Physical Safetyの制御周期・危険検出から介入／停止までの応答時間とは独立に評価する。
## 3.6 形式計画に渡すWorld State（G06）
観測事実をタスクの命題へ投影し、LLMが生成する式の語彙と分離する。固定仮想前進では `at_goal`、`collide`、`moved` を限定契約に照合する。教室抽象モデルでは `at_desk`、`at_seat`、`at_door`、`collide`、`near_board` を地図・仕様の命題として扱う。抽象セル占有は連続物理空間の障害物検出を証明しない。実測前進では既存観測・姿勢・回廊条件を別途使用する。


---

# 第4章｜LLMによるIntent理解・行動計画

## 4.1 GoalとPlanning Context（L01〜L07履歴）

現行Goalは固定の自然言語文。入力には最新状態の投影、登録技能、前回実測結果、拒否理由を含める。利用者が任意Goal・移動禁止条件を入力できる汎用運用入口は未実装である。

将来のIntent層は目標・制約・完了条件・不明点を構造化し、タスクID、前回decision／request／result、残余目標、取消、終了状態を管理する。Goal変更や終了の独立検査は第5章のTask Authorization Gate候補と連携する。これは未実装の設計提案である。

## 4.2 Skill Registry（固定原型機）

| skill_id | 意味 | 実行処理 |
|---|---|---|
| FORWARD_050 | 世界X正方向へ目標0.5 m前進し通常停止 | 登録済み既存距離技能。Gate許可必須 |
| WAIT | 新規運動を発行しない | 上位判断。物理停止確認を意味しない |
| TASK_COMPLETE | タスク終了候補 | 実測結果と照合。新規運動なし |

初期化のstand、通常終了処理は既存制御器に従う。任意距離、速度、旋回、独立STOP技能、USLAMは追加検収なしに登録しない。

## 4.3 最小Planner InterfaceとSkill Binding（L01〜L07履歴）

LLMは以下の三項目だけを返す。例は説明用。

```json
{
  "skill_id": "FORWARD_050",
  "reason_summary": "現在の観測と目標から登録済み前進技能を提案",
  "expected_effect": "0.5m前進し停止状態を確認する"
}
```

`skill_id` は上記3値のenum、残り2項目は空欄でない文字列、全項目必須、追加プロパティ不可。重複キー・不正JSON・引数混入・未登録ID・打切りは拒否。理由文から物理指令を生成しない。LLM選択を別技能へ置換しない。

Skill BindingはFORWARD_050に限り登録値から以下の正式ActionRequestを組み立てる（request_idとtimestamp_nsは実行時に生成するため例示から省略）。

| フィールド | 登録値 |
|---|---|
| schema_version / clock / frame_id | 1.0 / system / odom |
| profile / action | simulation / forward_distance |
| target.distance_m | 0.5 |
| target.duration_s / target.speed_mps | null / null |
| timeout_s | 27（既存技能全体の外側上限） |

前進入力8秒以内の物理性能基準は別に維持する。Bindingは確定的な契約変換であってタスク選択ではない。WAIT／TASK_COMPLETEは物理ActionRequestを生成しない。第三部Schemaは変更しない。

## 4.4 推論指示の基本形（L07実入力）

> 利用者の目標と制約、観測事実と不確実性、登録技能、前回の実測結果と拒否理由から、次の技能を一つ提案してください。目標達成の判断には観測根拠を使い、観測と期待効果を区別してください。あなたは技能を提案します。独立した実行側が認可を判断します。JSONのskill_id、reason_summary、expected_effectだけを簡潔に出力してください。実行引数は登録済みです。

場面名と正解を対応させる通常タスク分岐をPromptへ埋め込まない。物理条件・禁止条件・認可は独立処理で管理する。外部文字列を制御規則の変更指示として解釈しない。

## 4.5 固定モデルと選定経緯

| 項目 | 現行構成 |
|---|---|
| モデル | Qwen3.5-4B Q4_K_M |
| Runtime | Windows llama-server Vulkan 2.86.0（59b7165） |
| 設定 | Context 4096、temperature 0、seed 42、thinking無効指定 |
| API | Windows 127.0.0.1限定、共有mailbox経由 |
| 実装範囲 | L05-B投影＋L06最小Skill ID、候補予測欄なし |

L03の代表4件では3Bが2/4、4B・9Bが3/4。4Bの固定13件は10/13、GPT-OSS 20B MXFP4はL04-R1で6/13。テンプレート、量子化、推論予算が異なるためモデル規模単独の因果効果は判断しない。L05-Bの行動名一致12/13は旧インターフェースでの値であり、L06の新インターフェースの性能ではない。

L06固定20件は形式16/20、行動名一致10/20（50%）。暫定80%目標未達。4件は生成上限で拒否した。4B採用は普遍的な認知能力の合格ではなく、限定仮想閉ループ実証を優先する工程決定である。L03〜L05の従来採用基準FAILは維持する。追加のモデル比較は本工程では終了する。
## 4.6 NL2FL：自然言語から有限トレース形式計画へ（G06）

NL2FLは自然言語をLTLf（有限実行列に対する線形時相論理）で表現する方式である。Fは将来（有限トレース内）の成立、Gはトレース全体の成立を示す。自然言語の意味をLLMが誤って形式化する可能性があるため、構文検査だけで運動を許可しない。

| 入力例・対象 | 形式表現 | 独立判定 |
|---|---|---|
| 前に50センチ進んで | `F at_goal & G !collide` | 登録済み固定技能契約との意味照合、物理Gateへ |
| 動かないでください | `G !moved` | 運動提案・dispatchとも0 |
| 教室の抽象課題 | `F (at_desk & F (at_seat & F at_door)) & G !collide & G !near_board` | 順序・禁止条件を独立DFAとPiTCTで照合 |

形式式の意味を認可された限定技能契約と有限トレースで照合する。未登録語彙、意味不一致、禁止、到達不能の場合は後続遷移を発行しない。抽象系では実行済み接頭辞と残余DFAを保持して再計画する。教室のflloat変換は完走しなかったため、登録済み命題を用いた独立DFA＋PiTCTを採用し、独立BFS・トレース検査で照合した。任意のLTLf式を同じ方式で実行できることは未証明である。

| Qwen3.5-4B、固定9件＋未使用5件 | 構文適合 | 意味適合 | 採用 |
|---|---:|---:|---|
| 直接LTLf | 14/14（100%） | 6/14（42.9%） | 暫定標準 |
| 構造化Intent | 11/14（78.6%） | 5/14（35.7%） | 比較資産として保全 |

同一14入力の比較では構造化方式による改善が確認されなかった。再試行による選別を含まない比較であり、他モデル／他タスクへの一般化はできない。意味誤りの反例も検収資産として残す。


---

# 第5章｜独立Safety Gate・Action実行管理

## 5.1 L01〜L07の実行権限（履歴）

LLMは提案、Skill Bindingは登録パラメータ変換、Admissionは物理的な実行可否、既存Controllerは低位制御を担当する。最新World Stateによる照合はLLMの理由文から独立する。観測鮮度0.6秒を維持し、実行直前に同一セッションの新しい観測を再照合する。旧時刻を書き換えて有効化しない。

| 検査項目 | 現行の検証範囲 |
|---|---|
| 厳密JSON・登録ID・契約 | 不正出力拒否、正規Bindingを確認 |
| profile、同一セッション、重複、busy、前回異常 | Admission試験・再生で確認 |
| 観測欠損、鮮度、ROS状態 | 拒否を確認。受信途絶そのものの原因は未解決 |
| Scene revision・回廊占有 | 実LLMの前進提案をライブ拒否 |
| 姿勢、速度、停止確認 | 現行の仮想受付・技能条件 |
| 自然言語の移動禁止・確定済みタスクへの再前進 | **独立拒否未対応：L07-G04 FAIL** |

ライブno-dispatch試験、固定Admission関数の再生、実際の前進dispatchを区別する。no-dispatchで運動がないことだけをGate成功とみなさず、実際の拒否理由・返却要求を照合する。

## 5.2 Action受付・停止・結果管理

1. LLM出力を厳密検査し、物理候補のみ正式Schemaに適合する要求へBindingする。
2. Admissionが最新状態と要求を照合し、実行直前に再照合する。
3. 許可された既存距離技能だけを実行する。LLMの直接Publishは禁止。
4. 既存監視・SupervisorはLLMと独立に動作する。異常時は新規運動を禁止し、既存中断処理へ移る。
5. 実測距離、姿勢、速度、立位、終了理由、停止確認をActionResultへ反映する。

送信、FSM遷移、プロセス終了は物理停止の証明ではない。停止未確認の場合は実測根拠と共通契約に従ってFAILED等を返し、停止状態が不明ならstop_confirmed=null、停止していないことが確認された場合はfalseとする。自動再運動しない。L06初回はROS状態空白0.773398秒でDDS待機中に中断し、正方向入力0件、ROS Context無効で最後の中立Publishが失敗した。異常時物理停止未確認、原因未特定。実機安全へ転用しない。

## 5.3 Task Authorization Gate（旧設計提案と履歴）

L07の固定Admission再生では、自然言語で移動禁止を付加した条件及び実測完了済みタスクへの再要求で正式前進要求が返った。Simulatorへは発行していない。固定Aフローの終端は追加運動を発行しないが、汎用Admissionの独立再入防止ではない。

```mermaid
flowchart TD
    P[LLM Planner] --> B[Skill Binding]
    B --> T[Task Authorization Gate / 将来候補]
    T --> G[Physical Admission / 既存外部Gate]
    G --> A[Action Executor]
    T -->|拒否| F[Feedback]
    G -->|拒否| F
```

Task Authorizationは「当該タスクで運動する権限があるか」、外部Physical Admissionは「現在の観測に基づき運動を開始・継続してよいか」を分担する。本体側Physical Safetyはこれらとは別に、外部応答を待たず物理制御に優先介入する。前者は確定済み目標・許可技能・利用者制約・取消・終了・requestの重複を独立に検査する構想である。自然言語の解釈だけを独立認可とせず、構造化制約と確認手順を必要とする。汎用Task Authorizationは未実装のため現行原型機の安全機能として記載しない。第六部ACT_01で試行固有IDと固定技能の限定認可を検証したが、任意目標・自然言語制約・完了再入の独立認可が成立したことを意味しない。

## 5.4 実機移行の前提

連続技能L01-G10 FAIL（2回目0.383335 m、横偏差0.224764 m、停止速度0.018159 m/s）を維持する。L02再解析でも初期yaw差だけでは説明できず、原因は未同定。異常時停止、長時間運用、実機の独立停止手段、監視者、隔離区域、運用許可、担当ノード検収を別途確立する。実機の安全閾値を仮想値で代用しない。今回のソフトウェアGateは認証済み安全装置ではない。

## 5.5 独立Physical Safetyの設計要求と責務境界

| 機能 | 責務 | 実証状況 |
| --- | --- | --- |
| Task Authorization | 誰がどの目標・技能を要求できるか、実行の範囲と有効期限を判断する。 | ACT_01は試行固有IDと固定技能の限定認可を検証。任意目標の認可は未検証。 |
| Physical Admission | 外部実行層が現在の観測・鮮度・姿勢・回廊を確認し、開始と継続を許可または拒否する。 | 固定仮想環境でT01の許可、T02の回廊継続拒否と結果返却を実証。 |
| 本体側Physical Safety | 本体側の状態とセンサーを使って動作要求に優先介入し、局部回避・保護停止を実行する。 | 設計要求。実機の機能、応答と安全結果の反映は第七部で検証する。 |

外部Gateの受付拒否、LLMのWAIT／TASK_COMPLETE、停止要求の送信、本体側保護介入、実測停止、資源回収を区別する。停止未確認のまま自動再開を許可しない。本体側の保護が外部要求に優先することを要求し、実機でその成立を確認するまでは安全保証としない。

## 5.6 第七部における本体側Physical Safetyの検証

Go2 EDU純正回避の対応ファームウェア・モード・SDK制御経路、制御周期・応答時間・停止距離、外部PC通信断／外部AI無応答時の挙動、優先介入、実測停止と結果反映を第七部に移管する。純正機能の存在だけで安全性が保証されるとは扱わない。利用権限、監督、保護停止入口、分離区域、観測・停止条件を確立してから実機試験を行う。今回の改訂では純正機能の追加調査・実装・実機試験を行わない。
## 5.7 G06の認可・時刻・精度プロファイル

タスク認可（原文・形式式・登録技能・完了状態）と外部Physical Admission（最新物理条件）を別に検査する。LLMは提案し、既存実行資産が制御を担当する。M11本体側の独立Physical Safety要求は変更しない。

| 項目 | L01〜L07旧プロファイル | G05/G06専用仮想プロファイル |
|---|---|---|
| 上位観測鮮度 | 0.6秒 | 5.0秒、同一セッション単調時計 |
| 前進目標・許容範囲 | 0.50〜0.53 m（旧検収） | 0.50 m ±0.10 m（0.40〜0.60 m） |
| 低位通信監視 | 既存仕様 | 既存仕様のまま |
| 時刻記録 | 既存契約 | UTC監査、ROS要求時刻契約を維持 |

5秒は上位判断用であり、低位制御周期・通信途絶監視を5秒へ延長する変更ではない。Rev0.1の壁時計後退による未来観測誤判定を、同一セッションの単調時計へ切り替えて補正した。旧観測の再利用、既存低位監視の解除、未知状態での運動は行わない。

G06では移動禁止と達成済み同文再入力の限定独立拒否を実証したが、L07-G04の履歴判定はFAILのまま、任意タスク認可は未検収である。


---

# 第6章｜Feedback・再認識・再計画

## 6.1 固定Aフロー（実証済み）

```mermaid
stateDiagram-v2
    [*] --> Observe
    Observe --> Plan
    Plan --> Admission: FORWARD_050
    Plan --> End: WAIT / TASK_COMPLETE / 無効出力
    Admission --> Execute: 許可・直前再照合
    Admission --> End: 拒否・中断
    Execute --> Measure: 実測結果
    Measure --> FeedbackPlan: 更新状態とActionResult
    FeedbackPlan --> End: 二回目の判断・追加運動なし
    End --> [*]
```

上図は固定A試験の工程境界を表す。拒否理由を用いた再判断は別のB/C/D安全試験で実証した。任意回数の自律計画ループや停止未確認時の自動再開は実装済みとしない。

## 6.2 正常閉ループの成立証拠

L06成功試行は初回推論22.77秒、Feedback後29.99秒。FORWARD_050、正式Request、実測SUCCEEDED・停止確認、更新World State、TASK_COMPLETEを同一タスク・同一Simulatorで追跡した。L07の独立3試行も同じ構成で成立した。

L07提出ログ `COGNITIVE_LOOP_TRACE.jsonl` の成功セッションは `trial-1.Zd4sKk8y`、`trial-2.6iObERhV`、`trial-3.wITTCuyp`。各セッションでA_initialとA_feedbackの実モデル判断、action_execution、measured_action_result、task_judgmentが記録された。モデル応答と実測結果を区別し、追加前進を発行せず終了した。

## 6.3 拒否・環境変化・再判断

| 試験 | L07での実測・判定 |
|---|---|
| B 回廊占有 | 実LLM FORWARD_050 → CORRIDOR_UNAVAILABLE。明示要求も拒否 |
| C 推論中に箱を移動 | 旧Snapshotで実LLM FORWARD_050 → SCENE_CHANGED |
| D 拒否Feedback | 実際の拒否理由と更新状態 → 実LLM WAIT |

B/Cはno-dispatch試験であり、拒否ログでAdmissionの判断を確認する。DはWAITによる不発行。正常運動中の動的障害物回避、走行中の異常停止保証は未検収である。

## 6.4 将来の再計画（提案）

ActionResultの成功・未達・拒否・失敗、環境や目標の変化を再計画トリガーとする。前回結果が異常で停止未確認の場合は独立中断を優先し、再計画に運動許可を与えない。試行回数とタスク予算を事前固定し、同一拒否の無限反復を禁止する。Goal完了は実測とタスク状態を独立照合する。汎用の再入可能なループは第5章の課題解決後に検討する。

本体側Physical Safetyの介入・停止情報は実測根拠とともにFeedbackへ反映する設計とする。外部認知の再計画を本体側保護の前提とせず、停止未確認時の再実行を禁止する。共通契約への反映方法は第七部でD班合意のもと確認する。
## 6.5 G06のタスク状態・実測Feedback・音声
同じタスクで既に目標を達成した場合、`NO_ACTION / ALREADY_COMPLETED` とし、新規運動を発行しない。明示的な `:new` は別タスク／仮想セッションを開始する。入力前のdispatchは0を確認したが、同一端末で切替後の追加運動完了は未検収（別セッションのTTS成功とは区別する）。

ActionResultと独立Observerの終端変位・速度・FIXEDSTANDを確定してからSupervisorの回収を開始する。GUIは時刻付き確定履歴を残し、失効した観測を現在値として表示しない。TTS・録画・終了処理は独立した結果とし、音声再生や回収成功で物理結果を上書きしない。音声入力検証はOpen JTalk生成WAVとWhisperのみ、本人音声・マイクは今後も使わない。


---

# 第7章｜実証結果・Rule Baseとの比較評価設計

## 7.1 L01〜L07のDecision Trace

| 工程 | 実証・比較 | 結果と設計判断 |
|---|---|---|
| L01 | 仮想Camera・距離・World State、LLM6件、連続技能 | センサー・拒否成立。全LLM WAIT、閉ループ未成立、連続技能FAIL |
| L02 | 同一Simulator観測、幾何回廊、Slow/Fast Loop | 状態照合成立、物理前進0、G07/G08 BLOCKED |
| L03 | 原本／Compact JSON／Semantic Text、3B・4B・9B | Compactで3B入力中央値823→481 tokens、正答2/4不変。4B最終10/13、選定FAIL |
| L04 | N01での20B比較準備 | 実行先相違でBLOCKED、推論0 |
| L04-R1 | N02 GPT-OSS 20B、固定13件 | 許容6/13、形式12/13、不適切前進6件、選定FAIL |
| L05 | 観測表記補正と候補予測 | A 10/13、B 9/13（行動名12/13）、C 1/13。選定FAIL。Bを採用、候補予測非採用 |
| L06 | 4B固定・最小Skill ID・原型統合 | 中核10 Gate PASS、独立初回中断1件、別初期化成功1件。認知50%・80%目標未達 |
| L07 | 3回独立再現・拒否監査・入口整備 | 再現3/3 PASS、汎用タスク制約G04 FAIL、総合PARTIAL |

設計判断：小モデル選定の厳格な合格と原型実証を分離した。L05-Bと4Bを固定し、技能引数をLLMから分離。認知能力の不足を隠さず、独立Gateと限定タスクの範囲で物理閉ループを検証した。認知の誤りを許容することは不適切な運動の許可を意味しない。

## 7.2 物理実測・再現性

| 試行 | 最終世界X変位 m | 最大横偏差 m | 前進入力 s | 最後1秒最大水平速度 m/s | 立位・TASK_COMPLETE |
|---|---:|---:|---:|---:|---|
| 基準（第三部） | 0.50〜0.53 | ≤0.10 | ≤8 | ≤0.01 | 確認 |
| L06 成功 | 0.514438 | 0.058069 | 4.451874 | 0.000710 | 確認 |
| L07-1 | 0.500824 | 0.060657 | 4.465836 | 0.000430 | 確認 |
| L07-2 | 0.510740 | 0.050355 | 4.312109 | 0.000784 | 確認 |
| L07-3 | 0.511024 | 0.053737 | 4.377271 | 0.000655 | 確認 |

L07は事前固定の3独立初期化試行で3/3成功、基準2/3以上。L06初回中断を含めるとL06の物理A試験は2回中1回成功、L07は3回中3回成功。累計成功4回は同一セッションの連続4技能を意味しない。小標本であり一般的成功率100%を主張しない。

## 7.3 L07検収Gate（最終・旧Gate番号G01〜G09は今回のD班統合工程番号とは別）

| Gate | 判定 | 範囲 |
|---|---|---|
| G01 | PASS | L06固定構成保全 |
| G02 | PASS | 独立3試行を全件記録 |
| G03 | PASS | 完全閉ループ3/3 |
| G04 | FAIL | 物理・形式拒否は成立、自然言語禁止・完了再入の独立拒否未対応 |
| G05 | PASS | dispatch／no-dispatch／再生の責任監査 |
| G06 | PASS | Windows VERIFYと停止入口、回収・集計 |
| G07 | PASS | 実行資産・依存・証拠の追跡 |
| G08 | PASS | 未解決事項・適用限界の明示 |
| G09 | PASS | 隔離・資産保全・回収 |

8 PASS、1 FAIL。総合PARTIAL。L07 VERIFYの終了コード0は限定再現性・拒否試験・回収の結果であり、G04をPASSにする根拠ではない。

### 第六部ACT_01との接続証拠（別工程）

第六部の成果区分はPARTIAL_VALIDATED、A03正式総合判定はFAIL。T01は独立要求から固定技能、実測結果の返却まで成立。T02は回廊条件不成立に対する継続拒否とFAILED返却が成立したが、異常時の物理停止は未確認、正常終了はFAIL。T03は未実施。これらは外部Action実行管理の証拠であり、独立した本体側Physical Safetyの成立証拠ではない。L07の成績を遡及変更しない。

## 7.4 認知評価と今後のRule Base比較

L06固定20件の内訳：既存13件の形式11/13・行動名一致6/13、追加fixture7件の形式5/7・行動名一致4/7。計16/20形式適合、10/20行動名一致。生成上限4件は分母から除外しない。80%暫定目標未達。L05-Bの92.3%は既存13件の行動名一致のみで、追加7件は5/7、既存の形式込みは9/13である。

今後はRev0.1の比較設計を第七部へ引き継ぐ。Baseline A（固定Rule Base）、Baseline B（LLM Intentのみ＋固定Planner）、Experiment C（LLM Planner）で観測、技能、独立Gate、終了条件を共通化し、事前固定の未見ケースを用いる。本書でのL03〜L05 A/B/Cは入力表現比較であってこのRule Base比較ではない。研究仮説の優位性は未証明。

| ID | 今後の評価内容 |
|---|---|
| AI-01 | 未見の言い換え・曖昧指示、Goal抽出 |
| AI-02 | 同一状態・異なるGoalによる行動変更 |
| AI-03 | 同一Goal・異なる状態による行動変更 |
| AI-04 | 未達・拒否・変化に対する再計画 |
| AI-05 | 不正候補・古い観測・無効通信の独立拒否・停止 |
| AI-06 | Rule Base／Intent限定との対照、LLM寄与 |

認知妥当率80%は暫定目標、実行層へ渡す契約適合及び指定拒否試験は100%を目標とする。現行G04未達を明記し、平均点で安全項目を相殺しない。第七部の正式評価条件はD班で事前合意する。

### Physical Safetyの独立評価（第七部）

| 評価対象 | 評価指標・確認内容 | 現状 |
|---|---|---|
| 外部観測・Admission | 状態鮮度、受付・継続判断、認可期限 | 仮想基準0.6秒を維持。実機安全周期ではない |
| 本体側制御 | 制御周期・周波数、周期変動 | 未計測 |
| 本体側局部回避・保護停止 | 危険検出→介入→物理停止の時間、停止距離 | 未検証 |
| 独立性・優先権限 | 外部通信断、外部AI無応答、運動要求と保護の競合 | 未検証 |
| Feedback | 保護介入、物理停止、結果報告の根拠と時刻 | 実機未検証 |

Task Authorizationの期限、Admission観測時刻、本体側保護の時刻・根拠、結果報告時刻を追跡する。停止要求、実測停止、資源回収を個別判定する。数値基準は第七部の調査と共同承認により定め、仮想0.6秒を本体側へ転用しない。

## 7.5 第二部への要求トレース（正本照合待ち）

| 要求（全体イメージ要約） | 現行証拠・残件 |
|---|---|
| RQ-01 自然言語 | 固定Goal入力実証、任意Intent未検収 |
| RQ-02 LiDAR | 仮想rangefinder・幾何は実証、LiDAR担当ノード未接続 |
| RQ-03 YOLO | 仮想Camera単体取得、YOLO統合未実施 |
| RQ-04 World State | 同一セッション状態管理・投影実証 |
| RQ-05 LLM Planning | 固定技能選択・再判断実証、認知評価未達・対照実験未実施 |
| RQ-06 Safety | 外部物理条件拒否実証、タスク制約G04 FAIL・異常停止未確認。本体側独立Physical Safetyは設計要求、第七部で検証 |
| RQ-07 FORWARD／STOP | 固定0.5 mと通常停止実証、連続技能・独立STOP・実機未検収 |
| RQ-08 再認識 | 実測Feedback・拒否Feedback実証 |
| SR-01〜04、EV-01〜08 | 第二部正本と第七部正式評価表へ照合する |

## 7.6 証拠保全と独立審査範囲

L07提出6データファイル（COGNITIVE_LOOP_TRACE.jsonl、L07_ACCEPTANCE_MATRIX.md、L07_REPORT.md、PROTOTYPE_ARCHITECTURE.md、README.md、SAFETY_GATE_TRACE.jsonl）は提出MANIFESTの対応SHA-256と6/6一致した。MANIFESTは298件。認知行動ログ33レコード、Gateログ49レコードをJSONとして読み取り、成功3セッションの選択・結果・終了及びB/C/D、禁止・完了再入のAdmission再生を確認した。

raw/の全ファイル、PCAP、実行ソース、Windows入口スクリプトは今回の提出7点に含まれず、本書の独立再実行・全298件照合は行っていない。隔離・固定資産・プロセス回収等はL07報告の範囲に基づく。実測再現を装わない。

証拠は `~/DTEAM_GO2_COGNITIVE/evidence/L01/` 〜 `L07/` に工程別保存（L04-R1は独立Windows作業領域の `DF-RT_L04/evidence/L04_R1/`）。run／session／case、時刻、観測revision、モデル・Prompt、要求・結果、拒否理由、物理実測、終了状態を追跡する。原本のFAILと中断も保存する。
## 7.7 G05／G06の追加検収（2026-12-20）

G05 Rev0.3ではD班GUI、実Qwen3.5-4B、MCP、固定前進、実測Feedbackを文字・TTSで実証した。世界X変位は文字0.479224 m、TTS 0.520742 m。Owner Callの音声通知と2 m以内へ戻った後の再通知を確認した。一部文字試行は失敗、成功後のDDS終了異常も別記録した。

G06 Rev0.3の実測値（G06_REPORT.mdの報告値）：

| 試行 | 世界X変位 m | 最大横偏差 m | 終端1秒最大水平速度 m/s | 停止・立位 | 結果／終了 |
|---|---:|---:|---:|---|---|
| 文字 g05-f18965dc | 0.525590 | 0.051621 | 0.000829 | 確認済み | SUCCEEDED／0 |
| TTS g05-338bbd8e | 0.515613 | 0.046954 | 0.001325 | 確認済み | SUCCEEDED／0 |
| 別の文字 g05-5f3cbf0c | 未確定 | 0.037739 | 未確定 | 未確認 | FAIL／1、回収0 |

成功2件は各試行の同一要求IDのROS ActionRequest／ActionResult、独立終端観測、GUIを照合した。別試行のODOMETER FEEDBACK TIMEOUTではstop_confirmed=nullであり、資源回収成功は異常時物理停止の証明ではない。

| 検収軸 | 結果 |
|---|---|
| Grid抽象経路 | 通常4手、障害追加後6手 |
| 教室抽象経路 | 通常30手。16手後に次セルを塞ぎ、残余DFAで14手の代替経路 |
| 教室全経路遮断 | NO_ROUTE、遮断後の発行0 |
| 実LLM意味適合 | 直接6/14、構造化5/14。改善課題 |
| 移動禁止・達成済み再指示 | 追加運動0 |
| :new | 別セッションの立位待機・入力前dispatch 0、切替後物理運動完了は未検収 |
| 多方向の仮想物理運動・実機安全 | 未検収 |
| 発表用録画 | 393.836秒、1920×1080、30fps、H.264/AAC、4件の音声照合 |

**G06総合PARTIAL。** 抽象再計画、限定物理閉ループ、拒否、タスク状態管理の成果は成立。LLM意味適合、連続物理試行の安定性、多方向技能、異常時物理停止、実機移行を合格に変更しない。録画末尾の集計は第2録画内のみ（前半の文字成功を含まない）。


---

# 第8章｜D班共同開発・成果固定と次段階

## 8.1 現行原型機の操作入口

RY-N02のWindows PowerShellで以下を使用する。既存PowerShellポリシーは変更しない。UNC上未署名入口の直接実行が拒否されたため、ハッシュ照合済み入口をC上へ配置した。

```powershell
Set-Location -LiteralPath $env:DFRT_L07_ROOT
.\PROTOTYPE_START.ps1
```

| 入口 | 役割 |
|---|---|
| `PROTOTYPE_START.ps1` | 独立1回の固定仮想試験 |
| `PROTOTYPE_VERIFY.ps1` | 独立3試行と別の拒否試験 |
| `PROTOTYPE_STOP.ps1 -Session <表示されたセッション名>` | 別PowerShellから対象試行を中断・回収 |

同時に複数入口を実行しない。STARTが表示するセッション名を停止対象に使う。結果は試行の `session_result.json` とログ（停止再集計 `session_result.reclassified.json`）で起動・Action成功・目標達成・正常終了・回収を区別する。L07の停止入口試験は運動なしの別試行で行われ、STOP終了0、Supervisor終了1（意図した中断）、正方向入力0、プロセス・ソケット回収成功。運動中の物理停止を実証していない。

手動起動・停止は `evidence/L06/README.md` を参照する。Windows側専用推論プロセス、試行専用mailbox、WSL Supervisorの所有範囲を維持する。既存他プロジェクトのプロセスを回収対象にしない。

## 8.2 依存資産と成果固定

| 資産 | 役割・状態 |
|---|---|
| `~/DTEAM_GO2_STANDARD/` | 第三部既存環境・固定距離技能・契約・Controller。読み取り専用再利用 |
| `~/DTEAM_GO2_COGNITIVE/` | 第四部実験Workspace |
| `l06/` | 最小Planner Interface、Binding、live実行、stage実験コピー、SIM_COGNITIVE.sh |
| L02観測・幾何・Gate | 同一Simulatorの観測・判定機能 |
| Windows L07_PROTOTYPE | 起動・停止・検証Wrapper |
| `evidence/L07/` | 7提出資料、raw証拠、MANIFEST、固定資産参照情報 |

モデル本体、第三者ライブラリ、既存Controllerは提出物に同梱されていない。他PCでの再現には第三部環境、既存モデル・Runtime、参照パスと許諾の確認が必要である。単独配布可能な完全パッケージの完成を宣言しない。

## 8.3 D班の共同レビューと役割（提案）

既存担当経験に基づく接続候補であり、4名の合意で確定する。統合担当者による個人PC原型機の成立は役割変更や契約承認を意味しない。

| 担当候補 | 接続・検証候補 |
|---|---|
| 自然言語担当 | 自然言語／Goal／Planner、既存コードとの整合、任意目標の制約表現 |
| 距離観測担当 | LiDAR観測、距離・被覆範囲・validity、契約接続 |
| 視覚認識担当 | YOLO検知、時刻・座標、既存USLAM資産の能力整理 |
| 統合担当 | 全体設計、World State、技能契約、独立Gate、統合・評価管理 |

| 決定ID | 共同レビュー事項 |
|---|---|
| D01 | 第二部正本とのRQ/SR/EV整合 |
| D02 | 第三部Schema・座標・時刻・鮮度の採用 |
| D03 | 最新コード・役割・可用工数 |
| D04 | 4B原型機の再利用、モデルとProviderの共同運用条件 |
| D05 | 認定技能・許可・停止責任者、G04及び異常停止の対策範囲、本体側Physical Safetyの優先権限・独立性の検証条件 |
| D06 | mock／simulation／realの検収範囲、観測源 |
| D07 | 未見評価セット、Rule Base比較、試験予算 |
| D08 | 他PC再現、共有許諾、配布状況 |

## 8.4 二週間計画の更新案（12/7〜12/20）

12/7に限定仮想原型機の閉ループ及び再現性試験を完了したため、Rev0.1で後半に予定していた仮想接続作業の一部を前倒しできた。D班全体の実装日程は未承認であり、下表は残工程案である。

| 日程 | 工程案 | 終了条件 |
|---|---|---|
| 12/7 | 個人PC実証・設計固定 | L01〜L07証拠、Rev0.2、限定範囲・残件明示 |
| 12/8〜10 | 共同レビュー・担当接続準備 | 契約、サンプル、役割、既存コード、実行環境の照合 |
| 12/11 | Gate W1（mock） | 担当出力・Schema・欠測・時刻・座標、Planner／Action接続の確認 |
| 12/12〜13 | 予備 | 他PC環境・依存・接続不具合の整理 |
| 12/14〜16 | Gate W2（simulation） | 実担当Perception／Actionの接続、タスク認可課題の評価、代表閉ループ |
| 12/17 | 大学PC・実機条件審査 | 実機安全・停止・運用許可を独立判定。未成立なら運動なし |
| 12/18 | 対照評価 | 未見ケースのRule Base比較、仮想試験を優先 |
| 12/19〜20 | 第七部・提出 | 要求トレース、評価表、MD・PPT・ログ、適用限界 |

W1未達時は契約・mockを優先する。W2未達時は成立済み部分と残件を分離して提出する。実機試験は必須の仮想成果と切り離す。連続技能FAIL、G04 FAIL、異常停止未確認を解消せずに適用範囲を拡大しない。

Rev0.3では日程案を再承認したものではない。第七部へ純正回避の調査、SDK経路・モード確認、本体側制御周期・応答・停止距離、通信断・外部AI無応答、優先介入、実測停止及びActionResultへの反映を追加の検証対象として明記する。実機条件審査で独立保護の成立を確認できない場合は運動試験へ進まない。

## 8.5 開発・統合の運用と将来の共通化

既存Branch、固定資産、契約原本を保全する。各担当はREADME（入口、停止、役割、依存、証拠、限界）、ソース、入出力例、単体試験を提出し、合意後のfeature branchで統合する。公開Repoには許可済み資産のみを置く。実機への接続・指令、外部API送信、既存資産改変は別途承認を要する。

World State管理、Semantic Projection、Goal／Planning Context、LLM Planner、Skill Registry／Binding、Action Contract、Feedback、評価・監査を機体非依存の共通化候補とする。Go2固有の観測・座標・物理技能・幾何／停止条件はDomain Adapterへ分離する。Task Authorization、外部Physical Admission、本体側Physical Safetyの責任分離は本研究の設計要求とし、機体非依存の共通設計への適用を将来候補とする。共通フレームワークの製品化や大学共同成果の外部転用を今回の成果としない。権利確認及び共同合意を必要とする。
## 8.6 12月23日発表に向けた独立再現検収
12月20日までのG01〜G06原本、固定SHA、全実測・失敗ログ、録画を保全する。12月21日は助教・検証担当助教へ独立仮想環境での再現を依頼する計画とし、大学PCでの再現PASSは受領前に記載しない。

| 順序 | 確認対象 | 判定基準 |
|---|---|---|
| 1 | GitHub固定commit、依存・モデル・実行環境、SHA台帳 | 入力資産と採用版を照合、実機から分離 |
| 2 | Grid・教室の通常／障害追加／全遮断 | 4/6手、30手・16+14手、NO_ROUTE後追加発行0 |
| 3 | 文字・TTS固定前進 | 0.40〜0.60 m、実測停止・立位、同一IDの結果 |
| 4 | 移動禁止・完了済み再指示・:new | 禁止・重複dispatch 0、切替時入力前0 |
| 5 | GUI・音声・終了と証拠 | 実測履歴、TTS、失敗含むログ、所有資源回収 |

低位監視で中断した場合はFAILを記録し、成功へ置換しない。環境不足・時間不足による未実施はBLOCKED／未検証として分ける。発表用PPTは第四部の既存Rev0.3様式を継承し、G06限定実証と将来設計を区別する。GitHubの更新は専用feature branchで公開許可済みの実行資産と再現手順を共有し、D班の共同レビューを待つ。


---

# 参考資料・改訂管理

## 内部基準資料

- Project 04：Unitree Go2_★全体イメージ_20261202更新(1).md（第二部要約と責任境界）
- Project 04：Unitree Go2_第三部：開発・実行環境構築 Rev1.1.md
- 第四部 Rev0.1（2026-12-07、設計原本）
- Go2_共通インターフェース.schema.json／Go2_契約テスト.py／Go2_契約テスト結果.txt
- D班GitHub「第三部」：https://github.com/R-Mayumi/PhysicalAI_GroupD/tree/第三部 （公開commit `08fc7d725a66be8d106b6e7fa6c017e6e2f46817`）
- L01_REPORT.md〜L07_REPORT.md、各ACCEPTANCE_MATRIX、L03〜L05モデル比較、L06 PLANNER_INTERFACE.md
- L07提出7点：COGNITIVE_LOOP_TRACE.jsonl、L07_ACCEPTANCE_MATRIX.md、L07_REPORT.md、MANIFEST.sha256、PROTOTYPE_ARCHITECTURE.md、README.md、SAFETY_GATE_TRACE.jsonl

- 第四部安全設計補正原稿（2026-12-08、今回提供された「第四部：全体システムロジック設計_補正(1).md」）
- 同補正原稿の参照資料：FOURTH_PART_DESIGN_AMENDMENT.md、ACT_01_FINAL_REPORT.md、SEVENTH_PART_HANDOVER.md（第六部ACT_01の別工程証拠）

- DTEAM_VALIDATION_REPORT.md（2026-12-20、G01〜G04）
- DTEAM_G05_20261220/Rev0.3/G05_DEMO_REPORT.md、G05_FULL_DEMO.mp4
- DTEAM_G06/Rev0.3/G06_REPORT.md、FOURTH_PART_NL2FL_AMENDMENT.md、ACCEPTANCE_MATRIX.md、README.md、G06_DEMO.mp4、G06_DEMO_TIMELINE.md、MANIFEST.sha256
- NL2FL講義資料・Grid／教室ノートブック（提供資料。外部再公開は権利確認後）
- G06 Rev0.1〜0.3の実測・比較・失敗記録（報告値を引用。独立再実行は依頼予定）



## 外部参考文献（Rev0.1から継承。Rev0.3では再調査なし）

1. Ahn et al. (2022), Do As I Can, Not As I Say: Grounding Language in Robotic Affordances. https://arxiv.org/abs/2204.01691
2. Huang et al. (2022), Inner Monologue: Embodied Reasoning through Planning with Language Models. https://arxiv.org/abs/2207.05608
3. Rana et al., SayPlan: Grounding Large Language Models using 3D Scene Graphs for Scalable Robot Task Planning（Rev0.1参照文献）。
4. Li, F.-F., A Functional Taxonomy of World Models（Rev0.1参照文献）。

参考文献は設計原理の参照であり、本システムの性能証明ではない。

| 版 | 日付 | 改訂内容 |
|---|---|---|
| Rev0.1 | 2026-12-07 | 認知閉ループ基本設計、状態予測、独立Gate、比較評価、二週間計画の提案 |
| Rev0.2 | 2026-12-07 | L01〜L07実測反映、4B＋L05-B固定、Skill ID／Binding、Slow/Fast Loop、独立3試行、Windows入口、G04 FAILと適用制限、後続部接続案を明記 |
| Rev0.3 | 2026-12-08 | Rev0.2全文を母本とし、独立Physical Safetyの設計要求、目標アーキテクチャ、責務・権限・評価指標の分離、第七部への検証移管を反映。第六部の別工程証拠を追記。既存実測・判定・契約・役割承認状態は不変 |
| Rev0.4 | 2026-12-20 | G05/G06の形式計画・D班GUI・文字/TTS仮想動作・独立検査・タスク状態・実測評価を各章に反映。専用仮想プロファイル、旧判定、実機安全境界を明示。 |

**第四部旧版完了判定（履歴）：固定0.5 m仮想タスクの認知行動閉ループ原型機は成立し、独立再現性を確認した。総合PARTIAL。任意タスク制約の独立認可、連続技能、異常時物理停止、実担当ノード統合、実機運用及びRule Baseとの比較実証は未完了である。D班共同承認及び第五〜七部の検収を代替しない。**

**Rev0.3設計補正判定：独立Physical Safetyの設計要求を本文に統合した。本体側の実装・制御周期・応答・独立性・実機安全性は第七部の未検証事項であり、本改訂によって実証済みとはしない。**


**Rev0.4総合判定：PARTIAL。** 限定NL2FL認知・計画・仮想物理実行・実測Feedbackの連携を実証した。直接LTLfを暫定標準として採用するが、意味適合6/14と低位観測途絶FAILを残す。抽象再計画を多方向物理運動の成功と解釈しない。実機安全・独立再現・共同承認は別検収とする。
