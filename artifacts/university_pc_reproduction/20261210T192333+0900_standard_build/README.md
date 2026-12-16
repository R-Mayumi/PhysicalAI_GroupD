# 大学PC再現作業の入口

2026-12-10 JST、`investigate/sim-to-real`。**第三部ZIPの照合・展開、SDK2 C++配置、固定Python環境、契約試験まで完了。正式Simulator起動は依存不足でBLOCKED。** [最新の実測・検収報告](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)の12節を参照。

## 最新の作業先

```text
/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build
  workspaces/DTEAM_GO2_STANDARD/   今回展開・部分構築した標準Workspace
  evidence/                       コマンド・終了コード・試験結果・失敗ログ
  session.json                    ZIP期待SHAの利用者確認と施工先
  EVIDENCE_MANIFEST.sha256
  UNIVERSITY_PC_REPRODUCTION_REPORT.md
  README.md
```

ZIPは `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`。利用者が配布元期待値との一致を確認したSHA-256は `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b`。ZIP CRCと内部manifest（release 72件・固定資産33件・実行入口17件）はすべて一致した。

初回診断は `artifacts/university_pc_reproduction/20261210T183850+0900/`、ZIP受領時の記録は `20261210T192055+0900_zip_receipt/` に保全。各manifestは独立しており、初回証拠を書き換えていない。OneDrive作業先へのコピーは未実施。

## 現在確認済みの機能

- 新規 `envs/go2_sim`：Python3.10.13、公式固定SDK2 Python1.0.1、MuJoCo Python3.17.0等。固定20 package・pip check・隔離下import成功。
- 新規 `envs/go2_contract`：jsonschema4.23.0等、固定6 package・pip check成功。
- 原本オフライン契約試験19/19件PASS。試験用の独立ROSノードで5 Topic・10/10件の原文一致、正常受理・不正拒否PASS。
- 固定Go2モデルの受動演算と640×480 EGL描画PASS。Controllerによる固定立位や歩行の検収は未実施。
- SDK2 C++のconfigure/build/install成功。`r9_sdk2` に配布SDKライブラリ・DDS・header/CMake packageを配置。

オフライン契約試験は実機・ROS通信を使用せず再実行できる。

```bash
standard=/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build/workspaces/DTEAM_GO2_STANDARD
"$standard/envs/go2_contract/bin/python" -B "$standard/contracts/Go2_契約テスト.py"
```

ROS試験は配布原本 `verification/ros_contract/contract_probe.py` を変更せず、既存conda Humbleの独立プロセスで実施した互換性確認。user/net/PIDを分離し、loのみ、IPv4/IPv6 default routeなし、Domain1 / LOCALHOST_ONLY=1 / Fast DDS、QoS RELIABLE / VOLATILE / KEEP_LAST10を使用した。結果は `evidence/contract_transport_compatibility/` と `contract_check_compatibility.stdout.txt`。契約の班承認・実担当ノード統合は未成立のためENV-09はBLOCKED。

## 実在する起動・停止入口と現在の制約

以下は上記 `standard` 直下に存在するが、**標準ROS環境・Controller・C++ Simulatorが完成するまで起動不可**。今回、これらを使う正式試行は行っていない。

| 用途 | 配布原本の使用方法 | 原本ログ先（標準Workspace内） |
|---|---|---|
| SDK/ROS公式検収 | `bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。通常は自動終了、中断は起動端末のCtrl+C | `evidence/S04/official_runs/<日時_PID>/` |
| 通常Simulator | `./SIM_START.sh`。別端末 `./SIM_STOP.sh` | `evidence/S06/runs/<run>/` |
| Simulator自動検収 | 通常起動を停止・回収してから `./SIM_VERIFY.sh` を独立2試行 | 同runの `verification_summary.json` と各ログ |

`env/ros.sh` はAPT版 `/opt/ros/humble` を要求する。このPCはUbuntu24.04・conda Humbleで、標準入口のpreflightは失敗する。ROS Messageは `rosidl_generator_dds_idl` 不足、Guide ControllerはROS2 Control等の不足、C++ SimulatorはGLFW header不足とGCC13での付属ソースのコンパイルエラーがある。詳細は報告書12節と `evidence/{ros_overlay_compatibility_host,sim_cxx_build}.stderr.txt`、`controller_prerequisites.json`。

標準のUbuntu22.04/APT Humble作業環境か、承認済みnative依存・移植差分が次の条件。既存環境の更新、固定ソースや標準ROS入口の書換え、追加runtime wrapperの作成はしていない。R7入口のCyclone指定と大学PC指示のFast DDS条件の差も正式検収前に確認が必要。

## 第四〜六部と第七部参照

第四〜六部は実行資産・配布台帳・SHA表・PC差分が未受領。PROTOTYPE_START/VERIFY/STOP、P01_START/SCAN_01、A03_R06の入口は今回の第三部ZIPには含まれず、実行可能なものとして扱わない。第六部は非運動P01→静止P02を優先し、正式運動P04には別途Roy承認が必要。

第七部向け固定参照は初回作業先の `references/{machida,yoshida,uwb,lidar}`。commit・README・依存・入口は報告書U07一覧に記載。merge・担当割当・モデルAPI呼出し・実行なし。UWBの `--dry-run` やLiDARの `--check` も実機購読を行うため、この作業では実行しない。

## 回収・証拠の確認

今回の隔離試験の子プロセス・TCP/UDP待受は終了後0。最終確認で施工先に対応する所有プロセスの残留も0で、ホスト待受・時刻同期状態は初回診断時と一致した。現在停止操作が必要な所有プロセスはない。`.env` の内容閲覧・変更、実機接続、外部推論、GitHub pushは行っていない。

証拠manifestは最新の作業先で確認する。

```bash
cd /home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T192333+0900_standard_build
sha256sum --strict -c EVIDENCE_MANIFEST.sha256
```
