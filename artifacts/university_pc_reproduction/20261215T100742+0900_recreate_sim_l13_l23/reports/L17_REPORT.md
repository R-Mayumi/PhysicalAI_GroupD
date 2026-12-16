# L17 Native施工・検収

更新: 2026-12-15T10:53:18.930044+09:00

判定: **PASS**

原本parser拒否6件とbinding3件成功。Windows/UNC/Jobの役割は所有Native PID、loopback HTTP、共有mailboxへ移植。原本SYSTEM/OUTPUT_SCHEMA/API body不変。*.requestはID1回、*.started、原子的*.answer、props/ready/doneを実装。

実装そのもののfunction ASTによる非運動fixtureで正常・重複・古いanswer/started・不正JSON・HTTP timeout例外・異常HTTP応答・一時ファイル消失を検証。timeoutはHTTP80秒の例外handlerを注入して検証し、実際に80秒待ったtimeout試験とはしていない。実LLMは別証拠。実推論中doneで所有server停止・port0も実測。

実Simulator/Guideは固定立位のみ、実LLM B_blocked=WAIT、C_change=FORWARD_050、D_feedback=WAIT。scene変更後の前進提案をSCENE_CHANGEDで拒否、実dispatch0。自然言語の移動禁止・完了goal再入をproduction admissionがACCEPTEDにする既知G04 FAILも12件の非運動replayで再確認。完了状態はfixtureであり、今回の未達trialを完了実測と呼ばない。

互換失敗safety-01/02はROS/DDS entryのsymlink root解決不一致。実パスwrapperを二段で修正しsafety-03成功。初期2件はSimulator起動前、namespace回収。Waylandの装飾windowをMuJoCo本体と誤認する描画捕捉はwrapper互換差分として修正しL18の実画面を保存。

証拠: evidence/L17/{protocol-01,safety-01,safety-02,safety-03,admission-replay-01,operator-stop-01}/、patches/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
