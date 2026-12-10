# 大学PC再現作業の入口

2026-12-10 JST、`investigate/sim-to-real`。**第三部の照合・部分構築・契約試験まで実施済み。正式な立位・歩行検収と第四〜六部の再現はBLOCKED。**

- [調査・施工報告](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)：PC実測、使用版、U01〜U07/ENV-01〜09、成功・失敗・未実施、証拠位置。
- [不足物・不明事項一覧](MISSING_ITEMS_AND_OPEN_QUESTIONS.md)：PC側依存、未受領の配布物、OneDrive/別配布元の区分、確認先、再開条件。
- [元の大学PC施工指示](<../Project 04：Unitree Go2_大学PC環境再現_Codex施工指示.md>)：今回の範囲と基準。

## 施工先と証拠

```text
/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/
  20261210T183850+0900/                       初回診断・固定参照
  20261210T192055+0900_zip_receipt/           ZIP受領
  20261210T192333+0900_standard_build/        部分構築・契約試験
    workspaces/DTEAM_GO2_STANDARD/           今回の標準Workspace
    evidence/                               コマンド・版・終了コード・試験/失敗ログ
    EVIDENCE_MANIFEST.sha256
  20261210T195010+0900_branch_audit/          4ブランチの先端tree確認
  20261210T195949+0900_documentation_update/  文書更新・参照証拠の照合・文書の写し
```

ZIPは `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`。利用者確認済みSHAは `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b`。ZIP CRC、release72件・固定資産33件・実行入口17件を照合済み。第三部ZIPの再受領は不要。

過去の証拠・manifest・文書の写しを上書きせず、今回の更新は新しい文書スナップショットへ保存した。OneDrive提出用作業フォルダは未指定で、外部へのコピーはしていない。

## 現在確認済みの機能

- 新規go2_sim：Python3.10.13、公式固定SDK2 Python1.0.1、MuJoCo Python3.17.0等。固定lock・pip check・隔離下import成功。
- 新規go2_contract：jsonschema4.23.0等。原本契約試験19/19成功。
- 試験用の独立ROSノード：5 Topic・10/10件の原文一致、正常受理・不正拒否成功。既存conda Humble上での互換確認で、担当ノード統合の結果ではない。
- 同梱固定モデル：12 actuator、2秒の受動演算、640×480 EGL描画成功。Controllerによる固定立位や歩行の検収は未実施。
- SDK2 C++：configure/build/install成功。r9_sdk2に配布SDK/DDSライブラリ・header・CMake packageを配置。

実機・ROS通信を使用しないオフライン契約試験の入口:

```bash
standard=/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/workspaces/DTEAM_GO2_STANDARD
"$standard/envs/go2_contract/bin/python" -B "$standard/contracts/Go2_契約テスト.py"
```

既存の `tools/physical_ai/check_mujoco.py` も受動診断の入口として存在し、初回に隔離下で使用した。起動・停止用wrapperは新設していない。作業専用診断コードは各evidenceに保存している。

## 実在する正式入口と利用条件

次の入口は上記standard直下に存在するが、**必要な標準依存が未成立のため、今回の正式試行は未実施**。不足一覧M-01〜M-05/Q-02を解消してから使用する。

| 用途 | 配布原本の使用方法 | 原本ログ先（standard内） |
|---|---|---|
| 公式SDK/ROS通信 | `bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。通常は自動終了。中断は起動端末Ctrl+C | `evidence/S04/official_runs/<日時_PID>/` |
| 通常Simulator | `./SIM_START.sh`、別端末 `./SIM_STOP.sh` | `evidence/S06/runs/<run>/` |
| Simulator自動検収 | 通常起動を停止・回収後、`./SIM_VERIFY.sh` を独立2試行 | 同runの `verification_summary.json` と各ログ |

現在の主な失敗ログは `evidence/ros_overlay_compatibility_host.stderr.txt` と `sim_cxx_build.stderr.txt`。Guide依存は `controller_prerequisites.json`。ROS標準入口はAPT版 `/opt/ros/humble` を要求する。R7のROS側Cyclone指定と大学PC指示のFast DDS条件の差も正式検収前に確認する。

## 第四〜六部と参照資産

第四〜六部の実行本体・台帳・SHA表・PC差分は未受領。19:50 JST時点の各GitHubブランチも2文書のみだった。実際のアーカイブ名と限定共有の格納先は不足一覧A-01〜A-04/Q-05で確認する。第四部PROTOTYPE、第五部SCAN_01、第六部A02/A03_R06を第三部ZIPだけで起動可能とは扱わない。

第七部向け指定固定参照は初回作業先の `references/{machida,yoshida,uwb,lidar}`。README・依存・入口の一覧は報告書を参照。merge・API呼出し・実機実行はしていない。UWBのdry-runやLiDARのcheckも実機購読を行うため今回実行しない。

## 回収と整合性

施工終了時の隔離試験の子プロセス・TCP/UDP待受は0。施工先に対応する所有プロセス残留0、ホスト待受・時刻同期状態は初回と一致した。本更新では実行プロセスを追加していない。`.env` 内容閲覧、実機接続、外部推論、GitHub pushは行っていない。

各証拠のmanifestは、その作業先をカレントディレクトリにして確認する。

```bash
cd /home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build
sha256sum --strict -c EVIDENCE_MANIFEST.sha256
```
