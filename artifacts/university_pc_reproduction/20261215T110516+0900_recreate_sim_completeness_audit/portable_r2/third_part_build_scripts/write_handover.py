"""Write measured handover documents; preserve earlier project documents as snapshots."""
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path
import shutil
from ops import ROOT, STANDARD, OLD, UNDERLAY, status

workspace=ROOT.parents[2]
docs=workspace/'docs/university_pc_reproduction'
stamp=datetime.now(ZoneInfo('Asia/Tokyo')).strftime('%Y-%m-%d %H:%M JST')
pair=json.loads((ROOT/'evidence/l10_pair_summary.json').read_text())
standing=json.loads((ROOT/'evidence/l09_viewer_normal/standing_and_viewer.json').read_text())
session=json.loads((ROOT/'session.json').read_text())
audit=json.loads((ROOT/'evidence/final_audit.json').read_text())
assert audit['status']=='PASS'
assert json.loads((ROOT/'evidence/l12_final_contract/cleanup.json').read_text())['status']=='PASS'
snapshot=ROOT/'evidence/project_docs_before_handover';snapshot.mkdir()
for relative in ['UNIVERSITY_PC_REPRODUCTION_REPORT.md',
                 'docs/university_pc_reproduction/UNIVERSITY_PC_REPRODUCTION_REPORT.md',
                 'docs/university_pc_reproduction/MISSING_ITEMS_AND_OPEN_QUESTIONS.md']:
    source=workspace/relative
    if source.exists():
        dest=snapshot/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
shutil.copy2(ROOT/'loop_results.json',ROOT/'evidence/loop_results_before_handover.json')
status('L10','FAIL','配布検収器は独立2回PASS（ΔX=0.503088/0.512475m）。指示書を絶対世界Xと読むと0.435176/0.445203mで未達。基準の回答待ち。')
status('L11','PASS','通常Viewerの表示・resize/復元・停止、独立再起動後ENV-04/固定立位を確認。全体の正式収束はL10の座標基準確認待ち。')
status('L12','BLOCKED','最終構成で契約19/19・5 Topic/10件と回収/保全監査PASS。ENV-06の座標基準確認、ENV-09の班承認・実担当統合が未解決。')
loops=json.loads((ROOT/'loop_results.json').read_text())

gates={
 'ENV-01':{'status':'PASS','scope':'Ubuntu24.04/Conda Humbleのnative移植版。APT Humble標準環境の一致ではない'},
 'ENV-02':{'status':'PASS','scope':'受領ZIP既知SHA、固定資産33件、固定Git sourceの一致。入口互換差分は別manifest'},
 'ENV-03':{'status':'PASS','scope':'R7公式入口でSDK LowState/ROS LowState/ROS SportModeState各3件'},
 'ENV-04':{'status':'PASS','scope':'namespace隔離、2 controller active、12関節/odometer/IMU有限'},
 'ENV-05':{'status':'PASS','scope':'FIXEDSTAND6秒、最後3秒水平/Z変動各0.005m以下'},
 'ENV-06':{'status':'FAIL','basis':'指示書の最終世界Xを絶対座標として読む場合','bundled_verifier':'2/2 PASS; ΔX基準','clarification_pending':True},
 'ENV-07':{'status':'PASS','scope':'独立2試行とも物理立位復帰、終端1秒最大水平速度0.01m/s以下、鮮度'},
 'ENV-08':{'status':'PASS','scope':'通常停止、独立再起動でENV-04再成立、最終構成の13隔離試験の回収確認'},
 'ENV-09':{'status':'BLOCKED','scope':'原本契約19/19、試験用5 Topic/10件はPASS。D班承認・実担当ノード統合の証拠なし'}
}
(ROOT/'evidence/native_acceptance_matrix.json').write_text(json.dumps(gates,ensure_ascii=False,indent=2)+'\n')

def trial_table():
    rows=['| 項目 | 試行1 | 試行2 | 基準・読み方 |','|---|---:|---:|---|']
    first,second=[t['original_verifier'] for t in pair['trials']]
    for label,key,fmt,rule in [
        ('固定技能の移動量 ΔX [m]','distance_x_m','.6f','0.50〜0.53'),
        ('最大横偏差 [m]','max_y_m','.6f','0.10以下'),
        ('前進時間 [s]','forward_seconds','.6f','8以下'),
        ('終端1秒の最大水平速度 [m/s]','stop_max_horizontal_speed_m_s','.8f','0.01以下')]:
        rows.append(f'| {label} | {first[key]:{fmt}} | {second[key]:{fmt}} | {rule} |')
    rows.append(f'| 最終traceの絶対世界X [m] | {pair["trials"][0]["final_world_x_m"]:.6f} | {pair["trials"][1]["final_world_x_m"]:.6f} | 指示書を絶対座標と読むと未達 |')
    rows.extend(['| 物理立位復帰 | 確認 | 確認 | FSM表示だけで判定していない |',
                 '| 配布検収器 | PASS | PASS | ENV-04〜08を同梱コードで判定 |',
                 '| 隔離・回収 | PASS | PASS | 外部経路なし、残留process/待受0、PCAP drop0 |'])
    return '\n'.join(rows)

loop_table='| Loop | 判定 | 結果 |\n|---|---|---|\n'+''.join(
    f'| L{i:02d} | {loops[f"L{i:02d}"]["status"]} | {loops[f"L{i:02d}"]["detail"]} |\n' for i in range(1,13))
gate_table='| Gate | native移植版 | 根拠・限界 |\n|---|---|---|\n'+''.join(
    f'| {name} | {d["status"]} | {d.get("scope",d.get("basis", ""))}'+
    ('。配布検収器2/2 PASSとは区別し、回答まで絶対座標条件のFAILを保持' if name=='ENV-06' else '')+' |\n'
    for name,d in gates.items())

sections={
'L01':('現状確認・移植方針','旧Bを保全し、新規ext4作業先に2 ZIPをCRC/パス検査後展開。第三部ZIPの既知SHA、release72件、固定資産33件、固定5 checkoutを照合。native Ubuntu24.04＋読取り専用Conda Humble＋独立prefixを採用。Docker/Podman実行体・socketはなし。独立22.04 rootfsはnative解決不能時の代替であり、今回は不要だった。','evidence/l01_route.json、session.json、evidence/final_target_environment.json。隔離/EGL診断成功。初回tarのroot wrapper想定ミスはarchive一覧から修正し、初回ログも保持。'),
'L02':('Python・C++依存整備','同じPCの旧BにあるPython3.10.13/go2_sim/go2_contractを読取り再利用。SDK1.0.1、MuJoCo Python3.17.0、jsonschema4.23.0、pip check/lockを確認。GLFW3.3.6とGL開発headerをUbuntu公式debから独立配置し、yaml-cpp0.7/Boost1.78/fmt9.1/Eigen3.4と実compile/link/run成功。','evidence/l02_*、downloads/*manifest.json、evidence/dependency_inventory.json。基準Boost1.74/fmt8.1.1との差は維持して記録。system/Conda更新なし。'),
'L03':('ROS2基礎環境','Conda Humble/rclpy3.3.7、rclcpp16.0.3、Fast DDS2.6.4をunderlayとして使用。別user/PID/network namespace、loのみ、外部default routeなし、Domain1/localhost1で独立Pub/Subを実測。','evidence/l03_retry01/。5 Topic/10件のUTF-8原文一致、正常受理・不正拒否。設定QoSはRELIABLE/VOLATILE/KEEP_LAST10。Fast DDS discoveryのhistoryはUNKNOWN/depth0で返るため、history/depthのremote introspection成功とは扱わない。'),
'L04':('Unitree ROS Message overlay','固定668d1ec…に公式rosidl_generator_dds_idl0.8.1を独立供給。Humble生成器はbase EmPy4と非互換のため、独立PYTHONPATHのEmPy3.3.4を使用。定義を変更せず3 packageのビルド成功。','evidence/l04_*、evidence/l04_fast_v2/、evidence/l04_cyclone_v3/。LowState/SportModeState/HG LowState/Request各3件、各RMW12件。serialize/deserializeと全field一致。CDR paddingを意味の差として扱わずraw hashも別保存。CycloneはROS_LOCALHOST_ONLYが挿入するloと明示loの重複を除いた試験設定を使用。'),
'L05':('SDK2構築・局所通信','固定SDK2 C++ b7fec60…をconfigure/build/install。これは同梱libの配置でありSDK全ソース再compileではない。最小C++実リンク、Domain1/loの局所DDS送受信、Python1.0.1送受信を確認。','evidence/l05_isolated/、evidence/l05_cpp_*、evidence/l05_python_transport.stdout.txt。SDK側DDSとROS側DDSは別プロセス/必要RMWで扱った。'),
'L06':('MuJoCo C++ Simulator','固定1eb6642…とMuJoCo C++3.3.6を使用。jstestのcstdint追加、古いConda DDS header/libraryがSDK同梱DDSをshadowしない検索順でビルド成功。scene/mesh、物理パラメータは変更していない。','evidence/l06_cpp_simulator/。固定scene起動、SDK LowState52件/Sport48件、12関節/IMU有限。原本の常駐bridge threadに合わせ配布停止方式SIGTERMで終了（binary rc=-15、検証wrapper rc0）。受動状態のため立位PASSの代用にはしない。'),
'L07':('Guide Controller構築・Active化','ros2_control/Controller Manager2.54.4等15 packageと固定Guide2fb5ca6…の6 packageを独立構築。古いament版headerのALL依存、GCC13に必要なstdexcept、libcap検索パスを環境/ビルド互換差分として解消。制御則・gainは変更していない。','evidence/l07_active_retry01/。joint_state_broadcaster/Guide active、12関節/odometer/IMU有限。最初のcleanup検査はdaemonの非同期終了前に走ったためFAILを保持し、最大5秒のgraceful drainで再検証。実測0.115秒で残留0。SCHED_FIFOは権限不足の警告があり、管理設定を変更せず通常policyで検証した。'),
'L08':('公式通信・状態Feedback','配布R7 GO2_VERIFY.shを使用し、native ROS loaderとROS用Python実行パスだけを移植。SDK LowState、ROS LowState、ROS SportModeStateを各3件取得。R7はCyclone、Controller/契約試験はFast DDSを分けた。','evidence/l08_official_run.json、evidence/l08_r7_official/、evidence/l08_r7_official__l08_r7_official.stdout.txt。公式入口のPASS、L07でENV-04、終了回収を確認。'),
'L09':('固定立位検収',f'配布SIM_START/STOPを使用。FIXEDSTAND6秒、最後3秒のZ変動{standing["standing_metrics"]["Z_RANGE_LAST_3S"]:.6f}m、水平変位{standing["standing_metrics"]["XY_DRIFT_LAST_3S"]:.6f}mで各0.005m以下。実高さ0.386760m、roll/pitch有限で立位。','evidence/l09_viewer_normal/。原本monitor6001 sample、trace最大gap約1.87ms。Rendererの表示とresize/正常停止も実測。後続のL11では元サイズ復元後のロボット立位画面を保存。'),
'L10':('0.5m前進・停止検収','同一候補・SHA一致の固定tools/r1_drive.pyで独立2試行。配布検収器は2/2 PASS。指示書の「最終世界X」を絶対座標と読む条件は両試行ともFAILで、利用者に距離基準を確認中。技能・閾値・モデル・制御gainを変えて合格させていない。','evidence/l10_pair_summary.json、evidence/l10_trial1/、evidence/l10_trial2/。配布検収器のΔXと絶対座標を別判定。新たな候補を作って失敗を隠す試行選別はしていない。'),
'L11':('Viewer・通常運用・再起動','通常起動・立位画面の表示、自分のMuJoCo windowだけのresize/元サイズ復元、正常停止、独立再起動後ENV-04/固定立位の再成立を確認。OSの表示アクセス制御を変更していない。','evidence/l11_viewer_restart/。viewer_fixedstand.pngは実際のViewer window。正常停止/再起動の機能判定PASS。全体の正式収束にはL10の距離基準確認が残る。'),
'L12':('第三部総合検収・引渡し','最終native operational overlayで原本契約19/19、5 Topic/10件を再検証。取得元/版/ライセンス、互換patch、再構築手順、各Loop/ENV判定、失敗を含む全コマンドとSHAを保存。','evidence/l12_final_contract/、evidence/native_acceptance_matrix.json、evidence/final_audit.json。ENV-06の座標基準とENV-09の班承認/実担当統合が未解決で総合BLOCKED。第四〜六部、第七部、実機は施工していない。')}
for loop,(title,body,evidence) in sections.items():
    extra='\n'+trial_table()+'\n' if loop=='L10' else ''
    (ROOT/'reports'/(loop+'_REPORT.md')).write_text(f'# {loop} {title}\n\n更新: {stamp}\n\n判定: **{loops[loop]["status"]}**\n\n入力: `instructions/sim-to-real/` のRev0.2と既存B。固定版は `../session.json`、取得台帳は `../evidence/dependency_inventory.json`。\n\n{body}\n\n{evidence}\n{extra}\n実コマンド・終了コード・開始/終了時刻: `../evidence/commands.jsonl`。失敗試行は削除せず保存。次工程/再開条件は `../LOOP_STATUS.md`。\n')

rebuild=f'''# native移植版の再構築・通常運用

更新: {stamp}

対象はこのUbuntu24.04大学PCの第三部。Ubuntu22.04/APT Humble標準への一致や別PCでの完全再現は検証していない。既存の作業先で構築スクリプトを再実行するとappend-onlyログの重複検査で停止する。新しい利用者所有ext4作業先を用意し、以下の順で構築する。

1. `session.json`の2 ZIPをCRC/パス検査し、新規作業先に展開する。第三部の既知SHAは `{session['archives'][1]['sha256']}`。指示書ZIPのSHAは受領時の観測値であり配布元期待値の代用ではない。
2. `sources/git/`の5 bundleから固定commitをcheckoutする。版は元ZIPの`evidence/S02/source_manifest.tsv`。SDK Pythonの公式tarはroot wrapperなし、MuJoCo tarには`mujoco-3.3.6` wrapperがある。`sources/r9_mujoco_cpp/`を別のruntime候補へ複写し、MuJoCo/modelの相対linkを作る。既存Bは読取り参照のまま維持する。
3. GLFW3.3.6、GL開発header、cap/dw/elf開発依存は`downloads/`の検証済みdebから`dpkg-deb -x`で独立prefixへ展開する。sudo/apt installは不要。取得URL・SHAは各JSON。既存underlayの全629 package版/URL/SHAは`evidence/read_only_underlay_conda.lock.json`、必要なC++ライブラリは`dependency_inventory.json`。
4. `control_dependency_sources.json`、`dependency_sources_manifest.json`、`helper_tarballs_manifest.json`で固定したROS公式ソースを独立配置する。EmPy3.3.4/typeguard4.4.4は`prefix/python_deps`にのみ導入する。既存EmPy4やCondaのpackageを変更しない。
5. SDKを`-DBUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=<new>/r9_sdk2`でconfigure/build/installする。SDKは同梱配布libの配置である。公式rosidl_dds0.8.1を独立prefixへ構築後、そのprefixとEmPy3.3.4を使い、固定Unitreeの`unitree_api/unitree_go/unitree_hg`をcolconで構築する。`--merge-install --executor sequential -DBUILD_TESTING=OFF -DPython3_EXECUTABLE={UNDERLAY}/bin/python`、compile job上限2。sandboxでcolconの子プロセス待ちが停止する場合は同一ユーザーの通常ホスト端末で行う。
6. tcb_span/tl_expected1.0.2、RSL1.1.0、parameter_traits/generate_parameter_library0.5.0、backward_ros1.0.8を独立`control_deps`へ構築する。実行された成功コマンドは`l07_helper_*`/`l07_parameter_generator_python_install`。旧ament helperの独立コピーへ`patches/l07_ament_version_header_all.patch`を適用し、そのCMake DIRを明示する。base helperは書き換えない。
7. ros2_control2.54.4、realtime_tools2.15.1、control_msgs4.8.0、ros2_controllers2.54.1から必要15 package、xacro2.0.13を構築する。最終成功設定は`l07_controls_retry03`。native開発headerのinclude、`-include stdexcept`、共有libと実行ファイル双方の`-L<native_dev>/usr/lib/x86_64-linux-gnu`、独立ament helper DIRを指定する。
8. MuJoCo C++3.3.6 Simulatorは`patches/l06_gcc13_cstdint.patch`だけをruntimeコピーへ適用する。最終CMakeは`l06_sim_configure_retry02`。GL headerは`-I<glfw>/usr/include`、Condaの汎用includeは`-idirafter`に置く。DDSのheader/libはSDK同梱版を優先する（古いConda DDSとの混用を避ける）。SDK lib→GLFW lib→Conda libのlink検索順を維持する。scene、mesh、gain、物理設定は変えない。
9. 固定Guide2fb5ca6…を`--packages-up-to unitree_guide_controller hardware_unitree_mujoco go2_description keyboard_input`で6 package構築する。成功コマンドは`l07_guide_build`。`control_env.py`と`build_guide.py`にprefix/ABI/検索順の実設定がある。
10. `patches/native_ros.sh.patch`と`patches/native_GO2_VERIFY.sh.patch`を新規候補のみに適用する。native loaderはread-only Conda＋独立overlayを選び、R7のROS Pythonを3.10へ向ける。R7=Cyclone、Controller/契約=Fast DDSを別セッションで使い、ROS_LOCALHOST_ONLYによるlo二重指定に注意する。
11. 今回の`envs/go2_sim`/`go2_contract`は同じPCの旧Bにある検証済みvenvへのlink。旧Bを移動/削除する場合、新PCでは独立venvを原本lockと公式固定SDK sourceから作り直し、pip check/import/版/契約試験を検証する。既存venvを別PCへ丸ごと移植しない。
12. 原本`tools/r1_drive.py` SHA=`6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1`とSchema SHA=`cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe`を照合。L03→L04/L05→L06→L07→L08→L09→L10、独立再起動L11、最終契約L12を行う。失敗は別試行へ保存し、座標基準未解決のまま総合PASSにしない。

## 今回の通常起動・停止

通常端末1:

```bash
cd '{STANDARD}'
bash SIM_START.sh
```

別の通常端末2:

```bash
cd '{STANDARD}'
bash SIM_STOP.sh
```

完全停止後だけ、固定技能を使う配布検収器:

```bash
cd '{STANDARD}'
S07_R1_OBSERVE=1 bash SIM_VERIFY.sh
```

公式通信: `bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。取得通信と実行通信は分け、各仮想試験はuser/PID/network namespace、loのみ、外部default routeなし、Domain1/localhost1で実施。SDKのためにホスト全体へLD_LIBRARY_PATHやDDS設定を永続exportしない。Viewerの表示は同じユーザーのWayland/XWayland sessionを使い、xhost等の制御を緩めない。

ログ: 公式通信は`evidence/S04/official_runs/`、通常/検収は`evidence/S06/runs/`。後者の`verification_summary.json`は配布コードのΔX判定で、指示書の絶対世界X判定とは区別する。

## 実測と制約

{trial_table()}

立位・停止・再起動は成立。絶対世界Xを正式基準にするなら、固定技能/検収器との整合が必要。既存閾値・固定技能を無断変更しない。ENV-09はD班承認と実担当ノード統合の証拠が別途必要。管理権限、サービス停止、時刻設定変更、実機接続、外部推論API、GitHub pushは行っていない。

参考: [ros2_control Humble公式構築手順](https://control.ros.org/humble/doc/getting_started/getting_started.html)、[ROS公式indexのrosidl_generator_dds_idl](https://index.ros.org/p/rosidl_generator_dds_idl/)。実際に採用した版とハッシュはローカル台帳を正とする。
'''
(ROOT/'REBUILD_AND_OPERATE.md').write_text(rebuild)

report=f'''# Unitree Go2 第三部 native移植・検収報告

更新: {stamp} / 入力指示: sim-to-real.zip Rev0.2（2026-12-11） / branch: investigate/sim-to-real

**固定立位・0.5 m前進・停止は動作し、配布検収器は独立2回ともPASSした。総合判定はBLOCKED。** 指示書の「最終世界X」と固定技能のΔX判定に差があり、絶対座標条件は未達として保持する。ENV-09の班承認・実担当ノード統合も未確認。基準を変更して全体PASSとはしていない。

前回不足していたROS生成器、C++描画依存、Controller依存を既存環境を保全した独立prefixへ整備した。既存Bの証拠manifest、固定source、技能/SchemaのSHA一致を最終監査済み。過去報告は[12月10日の記録](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)、現在の再開点は[LOOP_STATUS.md](LOOP_STATUS.md)、残件は[不足物・不明事項](MISSING_ITEMS_AND_OPEN_QUESTIONS.md)。

## 作業先と入力

- 新規ext4作業先: `{ROOT}`
- 動作確認済みWorkspace: `{STANDARD}`
- 指示書ZIP: `/home/scg-hp2/Downloads/sim-to-real.zip`、14文書、受領SHA `{session['archives'][0]['sha256']}`（観測値）。
- 第三部ZIP: `/home/scg-hp2/Downloads/DTEAM_GO2_STANDARD_Rev1.1.zip`、既知SHA `{session['archives'][1]['sha256']}` と一致。再受領不要。
- 各Loop報告: 作業先の`reports/L01_REPORT.md`〜`L12_REPORT.md`。コマンド/終了コード/失敗ログは`evidence/commands.jsonl`と各stdout/stderr。入力原本・過去の失敗を上書きしていない。

## 実測

{trial_table()}

単独立位の6秒観測は6001 sample。最後3秒の水平変位 **0.000967 m**、Z変動 **0.000302 m**（各0.005 m以下）。高さ0.386760 m、roll約0度、pitch約-1.641度。停止後の独立再起動でもactive/12関節/odometer/IMU/固定立位が再成立した。

Viewerは表示、所有windowだけの800×600へのresize、1280×800への復元、正常停止を確認。[実画面（ローカル）]({ROOT}/evidence/l11_viewer_restart/viewer_fixedstand.png)。通常起動とSIM_VERIFYは重ねていない。

公式R7通信はSDK LowState/ROS LowState/ROS SportModeState各3件。最終native構成の原本契約は19/19、試験用ROS 5 Topic/10件はUTF-8原文一致・正常受理/不正拒否。実担当ノード統合の結果ではない。

## 距離基準の差

指示書L10の表記は「最終世界X 0.50〜0.53 m」。一方、固定技能は開始時の`start=latest`から`dx=latest[0]-start[0]`を計算し、`dx>=0.50`で前進を止める。配布検収器もDELTA_Xを評価する。今回、立位開始の絶対Xは約-0.071 mで、終端traceの絶対Xは0.435176/0.445203 mだった。

配布検収器の2 PASSは保持しつつ、指示書を絶対座標と読む場合のENV-06はFAILとした。利用者へ「絶対X」か「開始位置からの移動量ΔX」かを確認中。固定技能、model初期位置、gain、閾値、検収器を変えて帳尻を合わせていない。回答/配布元判断と適用根拠を記録してから正式判定を更新する。

## 構築と互換差分

| 項目 | 今回の構成 |
|---|---|
| OS/ROS | native Ubuntu24.04.5、read-only Conda Humble、rclcpp16.0.3/rclpy3.3.7。Ubuntu22.04/APT標準一致ではない |
| Python | 同じPCの旧BのPython3.10.13専用venvを読取り再利用。SDK1.0.1、MuJoCo Python3.17.0、契約jsonschema4.23.0 |
| C++依存 | GLFW3.3.6、yaml-cpp0.7、Boost1.78、fmt9.1、Eigen3.4、GCC13.3。system/Conda更新なし |
| ROS Message | 公式rosidl_dds0.8.1＋独立EmPy3.3.4、固定Unitree ROS2668d1ec…の3 package。Fast/Cyclone各4型12件の全field一致 |
| SDK/Simulator | SDK固定b7fec60…の配布lib配置・実リンク/局所通信。固定Unitree MuJoCo1eb6642…＋MuJoCo C++3.3.6、fixed scene/mesh |
| Controller | ros2_control/Controller Manager2.54.4等15 package、固定Guide2fb5ca6…の6 package |

主な差分はjstestの標準header追加、DDS header/lib検索順、古いamentのversion header生成順、GCC13用stdexceptとlibcap検索パス、native ROS loaderとR7のPython実行パス。制御則・gain・物理設定は不変。SCHED_FIFOの権限不足警告は残るが、管理設定を変更せず通常policyで約1000 Hzの状態を実測した。

固定Git sourceは4 upstream全て`git diff --exit-code`で不変。配布runtime entry17件の内容差分は`env/ros.sh`と`PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`の2件で、差分と元ファイルを保存した。生成器やテストharnessの失敗も全ログに保持。取得元/版/SHA/ライセンスは`evidence/dependency_inventory.json`、全Conda lockは`read_only_underlay_conda.lock.json`。

## LoopとENVの判定

{loop_table}

{gate_table}

## 起動・停止と再開

通常端末1:

```bash
cd '{STANDARD}'
bash SIM_START.sh
```

別端末で同じディレクトリから`bash SIM_STOP.sh`。完全停止後の配布検収器は`S07_R1_OBSERVE=1 bash SIM_VERIFY.sh`。公式通信は`bash PhysicalAI_GroupD/simulation/GO2_VERIFY.sh`。いずれも仮想専用のnamespace隔離を保つ。配布検収器のPASSだけで絶対世界X条件の成立とはしない。

通常/検収ログはWorkspaceの`evidence/S06/runs/`、公式通信は`evidence/S04/official_runs/`。再構築手順・最終compile/link/prefix設定は作業先の`REBUILD_AND_OPERATE.md`と各script/commands.jsonl。今回のvenv linkは旧Bの移動/削除で切れるため、その場合は原本lockから独立venvを再生成する。

最終監査で旧B manifest・固定資産33件・固定Git source一致、今回の所有process残留0、正常構成13隔離試験の回収を確認。NTP=yes/同期済み、timesyncd active/running。管理設定・時刻・サービスを変更せず、実機、外部推論API、第四〜七部の実装、GitHub pushは実行していない。生ログ/PCAP/画像はローカル作業先に保持し、自動共有していない。
'''
(docs/'UNIVERSITY_PC_REPRODUCTION_REPORT.md').write_text(report)
readme=f'''# 大学PC 第三部 native移植の入口

更新: {stamp}

立位・0.5 m前進/停止・再起動まで実動作を確認し、配布検収器は独立2回PASS。絶対世界XとΔXの基準確認、およびENV-09の班承認/実担当統合は未解決。

- [最新の移植・検収報告](UNIVERSITY_PC_REPRODUCTION_REPORT.md)
- [Loop別の状態・再開点](LOOP_STATUS.md)
- [現在の不足・確認事項](MISSING_ITEMS_AND_OPEN_QUESTIONS.md)
- [12月10日の原調査](../../UNIVERSITY_PC_REPRODUCTION_REPORT.md)

作業先: `{ROOT}`。動作確認済みWorkspaceと通常起動/停止のコマンドは最新報告に記載。詳細な再構築手順は同作業先の`REBUILD_AND_OPERATE.md`。旧BとそのPython環境は保全したまま読取り利用している。
'''
(docs/'README.md').write_text(readme)
(docs/'LOOP_STATUS.md').write_text((ROOT/'LOOP_STATUS.md').read_text()+f'\n詳細証拠と再開作業先: `{ROOT}`。\n\n次: 距離基準の回答/根拠を記録しENV-06を再判定。ENV-09は班承認と実担当ノード統合の証拠が必要。既存固定技能・閾値を改変して合格にしない。最終計測と終了監査は完了しており、通常の再検証を無条件に繰り返さない。\n')
old_missing=(docs/'MISSING_ITEMS_AND_OPEN_QUESTIONS.md').read_text()
new_missing=f'''# Unitree Go2 大学PC再現 不足物・不明事項一覧

更新: {stamp} / 現在の対象: sim-to-real Rev0.2の第三部L01〜L12

**前回M-01〜M-05の第三部native移植上の依存は解消し、公式通信・立位・前進/停止・再起動まで動作確認済み。** Ubuntu22.04/APT標準に一致したという意味ではない。第三部ZIPの再取得やOS/ROS入替えは不要。[最新報告](UNIVERSITY_PC_REPRODUCTION_REPORT.md) / [Loop状態](LOOP_STATUS.md)。

| ID | 現在の未解決事項 | 実測・必要な回答 | 再開条件 |
|---|---|---|---|
| R2-Q01 | L10「最終世界X」の座標基準と固定技能ΔX判定の差 | 配布検収器2/2 PASS、移動量0.503088/0.512475m。絶対終端X0.435176/0.445203m。利用者へ絶対Xか移動量ΔXか確認中 | 回答/配布元の適用根拠を記録する。回答までは絶対座標条件のFAILを保持。固定技能や閾値を無断で変更しない |
| R2-Q02 | ENV-09のD班契約承認・実担当ノード統合 | 最終native構成でも原本19/19、試験用5 Topic/10件はPASS。承認済みSchema版と実担当ノード版の統合証拠なし | 班/契約管理担当の承認証拠と実担当ノードの統合結果を受領・確認。試験用nodeの成功で代用しない |

旧Q-01のnative移植許可・旧Q-02のRMW別運用は、利用者指定のRev0.2に基づいて具体化して実測した。R7=Cyclone、Controller/契約=Fast DDSを別セッションで使用。元のUbuntu22.04/APT環境の構築を今回の成功と取り違えない。

第四〜六部の限定資産A-01〜A-06、対応版Q-03〜Q-05、OneDrive提出先Q-07は本12 Loopの対象外のまま。新しいZIPは14指示文書で、第四〜六部の実行資産を含んでいない。不要なLLM/model取得や外部推論はしていない。

具体的な確認文（未送信）:

> L10は「最終世界X0.50〜0.53m」、同梱固定技能/検収器は開始位置からのΔXを判定しています。大学PCでは2回ともΔX約0.50〜0.51m、物理立位復帰・停止・鮮度・回収は成立しましたが、絶対終端Xは約0.44mです。正式な距離の座標基準と、固定技能/検収器に対する適用根拠をご確認ください。

証拠: `{ROOT}/evidence/l10_pair_summary.json`。入力原本と失敗を含む全ログを保全。現在は所有process/待受を回収済み。

## 2026-12-10時点の調査記録

以下は旧時点の残件と第四〜六部の資産区分。第三部のM-01〜M-05/Q-01/Q-02を現在の未解決として読み替えない。

'''+old_missing.split('\n',1)[1]
(docs/'MISSING_ITEMS_AND_OPEN_QUESTIONS.md').write_text(new_missing)
historic=workspace/'UNIVERSITY_PC_REPRODUCTION_REPORT.md'
old_historic=historic.read_text()
note='> 2026-12-13追記: [第三部native移植の最新結果](docs/university_pc_reproduction/UNIVERSITY_PC_REPRODUCTION_REPORT.md)と[Loop状態](docs/university_pc_reproduction/LOOP_STATUS.md)を参照。本文以下は2026-12-10時点の履歴。追加施工で公式通信・立位・0.5m前進/停止・再起動は成立したが、距離の座標基準とENV-09は未解決。\n\n'
historic.write_text(old_historic.split('\n',1)[0]+'\n\n'+note+old_historic.split('\n',1)[1].lstrip('\n'))
snap=ROOT/'evidence/project_docs_handover';snap.mkdir()
for p in [docs/'UNIVERSITY_PC_REPRODUCTION_REPORT.md',docs/'README.md',docs/'LOOP_STATUS.md',docs/'MISSING_ITEMS_AND_OPEN_QUESTIONS.md',historic]:
    target=snap/p.relative_to(workspace);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(ROOT/'evidence/handover_state.json').write_text(json.dumps({'written_jst':stamp,'overall':'BLOCKED',
    'bundled_SIM_VERIFY':'2/2 PASS','literal_absolute_world_x':'2/2 FAIL; clarification pending',
    'ENV-09':'BLOCKED','project_report':str(docs/'UNIVERSITY_PC_REPRODUCTION_REPORT.md'),
    'rebuild_guide':str(ROOT/'REBUILD_AND_OPERATE.md'),'user_confirmation_pending':True},ensure_ascii=False,indent=2)+'\n')
print('12 Loop reports, measured acceptance, rebuild/operation guide and project documents written.')
