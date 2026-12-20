# G05 Rev0.3 検収表

| 工程 | 判定 | 実測根拠 |
| --- | --- | --- |
| D01 統合起動 | PASS | 実MuJoCo Viewer、G04の実状態、初期FIXEDSTANDを録画 |
| D02 文字入力 | PASS | 実Qwen3.5-4B → MCP → ROS Adapter → FORWARD_050。成功1件と失敗2件を保全 |
| D03 停止 | PASS | 成功文字試行の終端速度0.0030198994712316994 m/s。座標、姿勢、FIXEDSTANDを確認 |
| D04 TTS入力 | PASS | Open JTalk生成WAVを既存Whisperへ入力。認識「前に50センチ進んで。」、実LLM・MCP・物理実行、G04結果が成立 |
| D05 Owner Call | PASS | 同一Simulatorで遠距離通知、2m以内へ復帰、再離隔による2回目の通知と音声再生完了 |
| D06 q終了・回収 | PASS／制約あり | 最終Owner CallとTTS試行はqで終了0。成功文字試行はDDS assertで終了1。所有プロセスとUDP回収を確認 |
| 録画・再生 | PASS | H.264 1920×1080 30fps ＋ AAC、360.189秒。映像と音声の全区間デコード、画面標本と音声の照合 |
| 既存資産保全 | PASS | Rev0.2台帳と固定原本を再照合。シナリオはRev0.3独立領域 |

総合PASSは仮想環境で各シナリオを実証した判定。文字試行の異常時停止およびDDS終了の再現性は未確立。
