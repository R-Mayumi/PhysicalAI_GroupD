# Unitree Go2 標準開発環境｜第三部

このブランチはD班メンバー向けの利用入口です。構築・検収に使うパッケージは、班から案内される大学OneDriveのD班限定共有から取得します。

1. **PCを準備する**。WSL2 Ubuntu 22.04 x86_64、Python 3.10系、APT ROS 2 Humble、WSLg等のViewer対応を確認します。推奨目安はRAM 16 GB、SSD空き30 GBです。
2. **ZIPを受け取る**。大学アカウントでD班限定共有から DTEAM_GO2_STANDARD_Rev1.1.zip をダウンロードします。共有先とZIPのSHA-256は班内の案内で確認します。
3. **Codexへ渡す**。[個人PC環境再現のCodex施工手順](<Project 04：Unitree Go2_個人PC環境再現_Codex施工手順.md>)と[個人PC検収報告テンプレート](PC_ACCEPTANCE_REPORT_TEMPLATE.md)を添付し、ZIPの保存先と班から受領したSHA-256を伝えます。ZIPをまだ取得できない場合は、P01の診断から始めます。
4. **Simulatorを操作する**。構築完了後、標準Workspaceで ./SIM_START.sh、別端末で ./SIM_STOP.sh を実行します。自動検収は通常起動を停止してから ./SIM_VERIFY.sh を実行します。
5. **検収結果を共有する**。対象PCの実測値と証拠の保存先をテンプレートに記録し、班が指定した提出先を使います。

第4章の共通契約はD班承認前の提案版です。ENV-09には契約承認と実担当ノード間の統合検証が必要です。
