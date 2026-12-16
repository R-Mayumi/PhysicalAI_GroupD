# 大学PC再現作業の入口

2026-12-10 JST、`investigate/sim-to-real`。**第三部ZIPは受領済み。配布元の期待SHA-256が未提供のため、照合・展開・構築はBLOCKED。** 第四〜六部の実行資産も未受領。[実測・検収報告](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)を参照。

## 保存先

今回のローカル作業先:

```text
/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T183850+0900
  references/        固定commitの参照用ファイル（読取り専用）とupstream.git
  evidence/          PC実測、コマンド・終了コード、隔離・回収証拠、診断ソース
  workspaces/        空。標準環境は未構築
  EVIDENCE_MANIFEST.sha256
  UNIVERSITY_PC_REPRODUCTION_REPORT.md
  README.md
```

OneDrive作業フォルダは未確認。生ログ・画像・参照コードを共有先へコピーしていない。

## 現在、実在を確認した入口

以下のパスはcheckoutのルートからの相対パス。`references` は上記作業先の下を指す。

| 入口 | 使用方法・停止・証拠 |
|---|---|
| `tools/physical_ai/check_mujoco.py` | 既存 `.venv-ai/bin/python` で受動MJCF読込・描画する診断。今回、専用namespace内で `--render --output <新規証拠先>/mujoco_passive.json` を使用し自然終了。`evidence/mujoco_passive.json` とPNGを保存。DDS・Controllerなし。固定立位や歩行の検収にはならない |
| `references/part03/simulation/GO2_VERIFY.sh` | ファイル存在を確認した参照原本。**未実行**。原本の `bash simulation/GO2_VERIFY.sh` は旧配置 `~/DTEAM_GO2` とAPT Humble/CycloneDDSに依存。承認済みRev1.1版、配置差分、namespaceを照合するまで起動しない。原本ログ先は `~/DTEAM_GO2/evidence/R7_official_interface/<run>/` |

今回の隔離診断用ソースは `evidence/isolated_diagnostics.py`、`ros_diagnostic.py`、`collect_environment.py`。本作業専用の証拠であり、標準起動・停止wrapperとしては登録していない。初回失敗ログと修正後の `evidence/ros_diagnostic_retry1/` を両方保全した。

診断では `unshare --user --map-root-user --net --pid --fork --mount-proc` を使い、user/net/PIDの分離、loのみ、IPv4/IPv6 default routeなしを実測してからROSを起動した。ROS設定はDomain 1、LOCALHOST_ONLY=1、rmw_fastrtps_cpp。終了後の子プロセス・待受0を確認済みで、現在停止操作が必要な所有プロセスはない。

## 配布物受領後に照合する入口

次の入口は原本に記載があるが、**実行ファイルはローカル未受領**。起動可能なものとして扱わず、同名wrapperも追加していない。

| 部分 | 原本記載の起動・検収・停止 | 原本記載のログ先 |
|---|---|---|
| 第三部 | `./SIM_START.sh`、別端末 `./SIM_STOP.sh`、回収後 `./SIM_VERIFY.sh` を独立2試行 | 標準作業先の `evidence/personal_pc/<試行>/`。配布READMEで実際の入口と出力を照合 |
| 第四部 | Windows `PROTOTYPE_START.ps1` / `PROTOTYPE_VERIFY.ps1`、別端末 `PROTOTYPE_STOP.ps1 -Session <session>` | 配布L07の試行別ログ/mailbox。正確な位置は台帳受領待ち |
| 第五部 | Windows `P01_SCAN_01/P01_START.ps1 -Session <session>`、WSL `./SCAN_01.sh stop <session>` / `verify <session>` | `evidence/P01/raw/runs/<session>/`、検証結果は当該runの `verified/` |
| 第六部 | `run_acceptance.sh`、`run_trial.sh`、`supervisor.sh`、`lifecycle.sh`、`verify_formal.py` | 台帳で照合した新規試行先。P01非運動→P02静止を優先。正式運動P04は別途Roy承認が必要 |

native Ubuntu24.04向けの承認済み差分がないため、Windows/WSL入口をそのままLinux用と扱わない。公開第三部入口のRMWを勝手に書き換えない。

## 第七部向け参照

`references/machida`、`yoshida`、`uwb`、`lidar` に指定固定commitを保存した。対応commit、README、依存・入口は報告書のU07一覧に記載。コードのmerge、モデルAPI呼出し、実行はしていない。UWBの `--dry-run` やLiDARの `--check` も実機購読を行うため、この作業の診断入口には含めない。

## 再開に必要なもの

第三部ZIPは `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip` に保存されている。実測SHA-256は `a43fa2f5940e97c53f4c3c520ebe2d3aae84c12bd37ef7c8a9d25d124c2ba39b`。次に班が別経路で案内したZIPの期待SHA-256を受領する。第四〜六部には実際の配布台帳、アーカイブ/展開後SHA表、採用版と対象PC差分も必要。自分で計算したハッシュを承認値の代用にしない。

ZIP受領追補の証拠は `artifacts/university_pc_reproduction/20261210T192055+0900_zip_receipt/`。初回診断の保存先とmanifestは保全している。

証拠の整合性は作業先で確認できる。

```bash
cd /home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261210T183850+0900
sha256sum --strict -c EVIDENCE_MANIFEST.sha256
```
