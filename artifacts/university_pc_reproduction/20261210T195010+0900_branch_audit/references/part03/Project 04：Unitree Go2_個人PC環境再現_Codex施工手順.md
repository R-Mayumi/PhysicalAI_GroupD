# Project 04｜Unitree Go2 個人PC環境再現 Codex施工手順

この手順を受け取ったCodexは、利用者本人のPCでP01〜P07を順に実施する。動作資産はD班が承認したOneDrive配布パッケージを使う。対象PCの実測と証拠に基づいて判定し、前提不足はBLOCKED、実測不合格はFAIL、未計測は未検証と記録する。

着手時に、対象PC、D班の承認済み共有から取得した DTEAM_GO2_STANDARD_Rev1.1.zip のローカル保存先、班内の信頼できる案内から受け取ったZIPのSHA-256を確認する。ZIP入手前はP01を進める。認証が必要なダウンロードは利用者の大学アカウントのセッションで行い、認証情報や共有URLを報告・公開資料へ転記しない。

既存の個人Workspace、OS、ROS、venv、担当コード、DDS設定、契約原本を上書きしない。実機に通信・動作指令を行わず、通信試験はDomain 1・loopback専用名前空間に限る。管理者権限が必要な作業は、必要なコマンド・変更範囲・理由を示して利用者の承認を得る。独立した調査は継続する。ログと証拠は新規標準Workspaceの evidence/personal_pc/ 配下の試行別フォルダへ保存する。

## P01 個人PCの事前診断

WindowsとWSLのバージョン・ディストリビューション、CPUとアーキテクチャ、RAM、Linuxホームの空き容量、Ubuntu、Python、Git、CMake、APT ROS 2、Viewer対応、ユーザー／ネットワーク／PID名前空間、既存Workspaceを読み取り確認する。ネットワーク確認は承認済み取得先とloopbackに限る。標準前提はWSL2 Ubuntu 22.04 x86_64、Python 3.10系、APT ROS 2 Humble。推奨目安はRAM 16 GBと空き30 GB。非対応や不足の場合は実測と必要条件を報告し、既存環境の置換を進めない。

## P02 固定資産の受領と照合

D班限定共有の承認済みZIPを使用する。WSLから読める保存先と、受領済みの64桁のSHA-256を確認する。展開前にZIP自体のSHA-256を照合し、アーカイブを検査する。

~~~bash
printf '%s  %s\n' "$EXPECTED_SHA256" "$ZIP_PATH" | sha256sum --strict -c -
unzip -t "$ZIP_PATH"
~~~

アーカイブのメンバーが DTEAM_GO2_STANDARD/ の配下に収まることを確認する。絶対パス、配置先を抜けるパス、予期しないリンクがあれば停止する。Linuxホームに既存の同名Workspaceがある場合は上書きせず、利用者と独立した施工先を確定してから進める。新規の標準配置は $HOME/DTEAM_GO2_STANDARD とし、WSLのLinuxファイルシステム上で unzip を使い、実行権限を保持する。展開後、候補ルートで次を行う。

~~~bash
sha256sum --strict -c RELEASE_MANIFEST.sha256
sha256sum --strict -c sources/FIXED_ASSETS.sha256
~~~

固定checkoutのコミット、ソースの取得経路・SHA-256を同梱の固定資産台帳で追跡する。承認済みの版・ハッシュ・取得先が不明、照合不一致、または資産不足の場合はP02をBLOCKEDとする。最新版や代替資産へ切り替えない。

## P03 標準開発環境の構築

展開後のパッケージ内READMEを入口に、同梱の再現ガイドに記載された順序で固定checkout、承認済み差分、Python専用venv、ROS Message、SDK2 C++、MuJoCo C++、Guide Controllerを構築する。PythonとROSのシェルを分離する。固定HEAD、採用済み入口のハッシュ、SDK2 Python import、pip check、ROS型、生成物と参照パスを確認し、実行コマンド、版と終了コードを保存する。既存build・install・venvをコピーしない。

## P04 公式SDK／ROS通信検収

同梱の公式通信手順に従って 公式検証入口 PhysicalAI_GroupD/simulation/GO2_VERIFY.sh をBashで起動する。Domain 1、loのみ、外部経路なしを実測確認する。SDK LowState、ROS LowState、ROS SportModeStateを各3件以上観測し、正常終了とプロセス・ソケットの回収を確認する。ログと隔離の証拠を保存する。

## P05 Simulator検収

他の仮想環境を読み込んでいないBashから ./SIM_START.sh、別端末から ./SIM_STOP.sh を使う。起動時はController active、12関節、odometer／IMUの有限値、FIXEDSTANDで6秒観測、最後3秒のZ変動と水平変位が各0.005 m以下を確認。停止・回収を確認後、./SIM_VERIFY.sh の独立2試行を実施する。通常起動と自動検収を重ねない。

各試行で最終世界X変位0.50〜0.53 m、最大横偏差0.10 m以下、前進時間8秒以内、中立後の物理立位、最後1秒の最大水平速度0.01 m/s以下を照合する。FSM表示に加えて姿勢・Z・速度と状態鮮度を確認する。観測できない立位復帰はENV-07 FAIL。終了時の残留なしと再起動でのENV-04達成を記録し、全試行の証拠を保存する。合格までの自動再試行は行わない。

## P06 共通インターフェース検収

パッケージ内の共通インターフェース開発ガイドに従う。原本を照合して専用venvでオフライン原本テスト19項目を実行し、終了コードを保存する。専用loopback名前空間の試験用ノードで、/groupd/detection、/groupd/robot_state、/groupd/world_state、/groupd/action_request、/groupd/action_result の送受信一致、正常受理・不正拒否を確認する。型はstd_msgs/msg/String、QoSはRELIABLE／VOLATILE／KEEP_LAST 10。試験用ノードの結果と実担当ノード間の結果を別々に記録し、契約承認または担当ノード統合の証拠が不足する限りENV-09はBLOCKEDとする。

## P07 検収報告

[個人PC検収報告テンプレート](PC_ACCEPTANCE_REPORT_TEMPLATE.md)にRev1.0から継承したENV-01〜09の基準で判定を記入する。使用版、実測値、試行数、終了コード、証拠の保存先を残す。別PCで得られた記録は参考扱いとする。FAIL／BLOCKED／未検証には影響と対応案を書き、通常運用、異常時安全停止、実担当ノード統合の判定を区別する。
