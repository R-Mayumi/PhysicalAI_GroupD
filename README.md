# DF-RT 第四部 Rev0.4｜独立再現入口

[第四部Rev0.4 PPT](docs/Part04_Rev0.4.pptx) · [設計MD](docs/DF-RT_Part04_Rev0.4.md) · [発表用録画の入手先](docs/VIDEO.md)

## 1. 仮想環境のセットアップ

1. Ubuntu 22.04 WSL2／WSLg、ROS 2 Humble、既設の第三部固定MuJoCo＋Controllerを用意する。大学PCのUbuntu Native／Condaは別途互換検証する。
2. 第三部・B03・B02観測契約は [固定依存](docs/DEPENDENCIES.md) に従い共有元から受領する。同ページのG03・G04固定コミットを取得する。
3. Open JTalk、PulseAudio／WSLg、Whisper-small CT2、MCP用Python 3.11以上を用意する。local.env.exampleをlocal.envにコピーして自分のPCの絶対パスを設定する。
4. Qwen3.5-4B Q4_K_Mを [固定依存](docs/DEPENDENCIES.md) の設定でlocalhostのllama-serverに起動する。WSLからWindows側loopbackを利用する場合はlocal.envのDFRT_CURLを設定する。

## 2. 通常起動と独立検証

| 手順 | 検証 |
|---|---|
| **./RUN.sh classroom** | http://127.0.0.1:8765/ で通常、障害物追加、全経路遮断。NO_ROUTE後の発行0を確認しCtrl+Cで終了。公開例は独自地図 |
| **./RUN.sh** | 同じURLとMuJoCo Viewerを開く。端末で「前に50センチ進んで」と入力し、実測Feedback、停止・立位、TTS成功通知を確認 |
| 同じ指示を再入力 | NO_ACTION／ALREADY_COMPLETEDと追加発行0を確認 |
| :new の後に :tts | 新しいセッションの初期立位を待つ。Open JTalk生成WAV→Whisper→MCP→実測とTTS通知 |
| :new の後に「動かないでください。」 | 拒否、技能起動0、TTS拒否通知 |
| q またはCtrl+C | 所有プロセス、終了コード、UDP残留なしを確認 |

オフラインの計画計算は python3 -B classroom.py --check。文字1回の自動実測は ./RUN.sh --verify。

講義由来の元の教室は、許諾済みの2ノートブックをinput/に配置し、形式計画専用環境を用意して ./RUN.sh reference。続いて mkdir -p evidence/classroom と python3 -B dynamic_paths.py で残余探索・遮断を再現する。公開例を講義教室の実測に代用しない。

## 3. 判定と証拠

上位鮮度5.0秒、目標0.50m、許容0.40〜0.60m。停止・立位と同一request_idを照合する。既存低位監視を変更しない。オドメトリ途絶はFAIL、必要依存の不足はBLOCKED。本工程はTTSのみ使用する。

実行時ログはsim/runs/、基準機の記録は [実測報告](docs/G06_REPORT.md)、[検収表](docs/ACCEPTANCE_MATRIX.md)、[失敗・終了処理](docs/DIAGNOSIS.md)。G06はPARTIAL、直接LTLfの意味適合6/14、別文字試行の受信途絶FAIL。異常時物理停止、多方向物理技能、実機安全、大学PCでの独立再現は未検証。

N02別作業コピーの公開候補で入口を実行した結果は [Rev0.4統合検収](docs/INTEGRATION_VERIFICATION.md)。当該試行の低位オドメトリ途絶FAILを保全した。
