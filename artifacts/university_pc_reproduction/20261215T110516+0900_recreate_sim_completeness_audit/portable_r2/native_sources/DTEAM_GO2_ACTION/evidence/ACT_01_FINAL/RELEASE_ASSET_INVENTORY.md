# ACT_01 固定資産台帳

A05は既存の実行資産を読み取り参照する。正式実行の基準はRev0.6。A02の固定実装と第三部の固定実行環境に依存する。以下のハッシュはRev0.6の凍結台帳から採取し、読取り時にも照合した。配布承認や第三者資産の再配布を確定する資料は含めていない。

| 区分 | 用途・資産 | SHA-256 |
| --- | --- | --- |
| 保全・実行条件 | [check_integrity.sh](../A03_R06/implementation/check_integrity.sh) | 426b0d066b80e55448f8f9ee1b5029b9a8e14b127b53666f575af045e95e126b |
| 計測・検収 | [check_p02.py](../A03_R06/implementation/check_p02.py) | 528789ee06658c0dff76a56b459b243c44b6f124130819483ffc75f8ab7cc390 |
| 計測・検収 | [check_times.py](../A03_R06/implementation/check_times.py) | 367e404d6e00893352a23d25f0e5eb168becebaf355d41b0ca251ab44b7ebda9 |
| 正式実行 | [client.py](../A03_R06/implementation/client.py) | 4648b0498ba2768ae4a0e1af566b5aec47e195f55c102bbac6652fb84f7cfe97 |
| 正式実行 | [controller_check.sh](../A03_R06/implementation/controller_check.sh) | 2ded8d436cb5daaca7ac53777102e8ea9849916cbefd8c561945d8582dc7ce3e |
| 採用入口 | [freeze_and_accept.sh](../A03_R06/implementation/freeze_and_accept.sh) | cc2b6952112b441823ac51fd646e178e2392c8f39885c8c021c785f4c1893c5c |
| 正式実行 | [geometry.py](../A03_R06/implementation/geometry.py) | 22b1b621f5ef9af83c3074d4364aa5fd32a1923b69a2c32b796d595847cf1a1b |
| 正式実行 | [lifecycle.sh](../A03_R06/implementation/lifecycle.sh) | ce1b9c46271e6a545255d51ef5a1861c6f2fa778cb8ff896a8c12bd5a1238125 |
| 正式実行 | [list_controllers.py](../A03_R06/implementation/list_controllers.py) | aabf21d369e1681ccb8d91780dc90374ab891e7bcb1a2f8337538109e3a9a2e6 |
| 正式実行 | [observe_trial.py](../A03_R06/implementation/observe_trial.py) | 444731d5081476a3524833eba21690717a4fe51f4b889e2463f0427d54c4a6e8 |
| 正式実行 | [record.py](../A03_R06/implementation/record.py) | 52eaba05e807f6e958bcbfb66705e3f5e5ba28d8469936f03626c10b08de1821 |
| 採用入口 | [run_acceptance.sh](../A03_R06/implementation/run_acceptance.sh) | bbb4d40a8dbbcfe54959d3ab8d058439967c87bbf33eaaf0b346bdfff9522499 |
| 正式実行 | [run_trial.sh](../A03_R06/implementation/run_trial.sh) | 99f9881f6bbd7502183fe0e7da2b375e37cd1a1ae6963d4cca5d6e1f731b847c |
| 初回Debug・非採用 | [service_workflow.sh](../A03_R06/implementation/service_workflow.sh) | 57e8fcacb4d7af35479060a9c0daa343e5a8623c902db6eaf4bb67b1f43822e1 |
| 採用入口 | [service_workflow_passive.sh](../A03_R06/implementation/service_workflow_passive.sh) | d4cd7a346c3866fc0622ed7314acd0c558367f3b3e2da3b08e51c708bec357cd |
| 正式実行 | [supervisor.sh](../A03_R06/implementation/supervisor.sh) | 8b0afdd42c5809de2335bab2ac88d2706c5a043ab96a333c4ac44e2e682c88b4 |
| 計測・検収 | [verify_formal.py](../A03_R06/implementation/verify_formal.py) | 9e81bec7758bed93af61a87238e9ae6a28b5950539ae57461ee5cab953934f29 |
| 計測・検収 | [wait_probe](../A03_R06/implementation/wait_probe) | c24f3104d5813ad3df38439c0b16a863d32ce55bc5ac9b184b6bda9df08f3d0f |
| 計測・検収 | [wait_probe.cpp](../A03_R06/implementation/wait_probe.cpp) | 72d2f790a3c780430b8bfbcb46551afbf13fc0b4a71912d14ea42e5a77ec55cb |
| 計測・検収 | [wire_check.py](../A03_R06/implementation/wire_check.py) | 2cc65ac36f77d045822900af877d65bcc2d0160a5180bdb6ebdf8b3ae4478f69 |
| 第三部固定依存 | [r1_drive.py](../../../DTEAM_GO2_STANDARD/tools/r1_drive.py) | 6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1 |
| 第三部固定依存 | [Go2_共通インターフェース.schema.json](../../../DTEAM_GO2_STANDARD/contracts/Go2_共通インターフェース.schema.json) | cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe |
| A02固定実装 | [ros_node.py](../../src/ros_node.py) | f3e258caea655a43a9819aa478c939390a748293e539474097954d91e1943b94 |
| A02固定実装 | [adapter.py](../../src/adapter.py) | d97c85ecb88b588c38b965bb71ebfc208747715e504ba6eb6682099232e5386a |
| A02固定実装 | [executors.py](../../src/executors.py) | 8ec507486f09a913eb117dcd04a5576cf7cc05a8fb07cf370b8c2f964ccc12e3 |
| 第三部固定依存 | [ros.sh](../../../DTEAM_GO2_STANDARD/env/ros.sh) | 30c104003edbbd6f1759309eb01620d65d9e04effe88d7fe10fcb5db48444707 |
| 第三部固定依存 | [dds.sh](../../../DTEAM_GO2_STANDARD/env/dds.sh) | 9e5a40f5738f9ff2a2eedfdcc5a99fc1cb7b0fafd4d72a6e010e43ee1ff8b668 |
| 第三部固定依存 | [unitree_mujoco](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/simulate_r9/build/unitree_mujoco) | 649fdffb2ab293c1046efdd4a39bc7bdb728a250b01b83306679b139c0567dcf |
| 第三部固定依存 | [scene.xml](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/unitree_robots/go2/scene.xml) | 6c1fda780e7883665d1c84113b9275b6d448f586a8b1c110e438a37417cbccd0 |
| 第三部固定依存 | [go2.xml](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/unitree_robots/go2/go2.xml) | 2014a3d76e30f17ab9447d8a67bd015291f74fa4d71ae30d005f1a32bd693d4b |
| 第三部固定依存 | [config.yaml](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/simulate_r9/config.yaml) | 9048c478683c1418a765612503a688e627775d5f66308d57567aa7ebe07a3e6d |
| 第三部固定依存 | [r9_d11_trace.py](../../../DTEAM_GO2_STANDARD/upstream/r9_mujoco_controller_candidate/R9_FREEZE/scripts/r9_d11_trace.py) | b909e04b92ab8bd0e1ac9f168b585afa853c7bdc639403fbd1c8ed192216eb6a |
| 第三部固定依存 | [libunitree_guide_controller.so](../../../DTEAM_GO2_STANDARD/upstream/r9_mujoco_controller_candidate/install_r9/unitree_guide_controller/lib/unitree_guide_controller/libunitree_guide_controller.so) | 2443ca7b8030e6864b92c1e1819c0b517c8f73d190d272c0563b380e1e718734 |
| 保全・実行条件 | [FORMAL_PLAN.md](../A03_R06/FORMAL_PLAN.md) | 927a7bc3ee5d03573cb3daf7427717eb4b783a66a1c3f37110f9e1cf52902217 |
| 保全・実行条件 | [P01.status](../A03_R06/P01.status) | c26de83abdc9496cd1301470918ec39ecca1cf389ef0ae1c6504da1800d1c431 |
| 保全・実行条件 | [P02.status](../A03_R06/P02.status) | c26de83abdc9496cd1301470918ec39ecca1cf389ef0ae1c6504da1800d1c431 |
| 保全・実行条件 | [p02_verification.json](../A03_R06/debug/p02-01-0f756b65/p02_verification.json) | b1e62b1586fe26c344fb0b7e7399146acbeae35199432b8ff6199fef24f4c087 |
| 保全・実行条件 | [r06_time_summary.json](../A03_R06/debug/p02-01-0f756b65/r06_time_summary.json) | 01c660c85da2e917570c77edda7b1309e15ffd6e3f54caf2ebe96d0714c8ab0f |
| 保全・実行条件 | [service_before_formal.log](../A03_R06/raw/service_before_formal.log) | 5421b3b2c6a72e4391ef5756e4a46642e2e020bce368ea85b406ebf0ef0613ca |

## 凍結実行が読む補助依存

- [r9_c10_hardware_only.launch.py](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/r9_c10_hardware_only.launch.py)。SHA-256 ef316b0fa1d78473a1923578b3ce938cbbec7c13d461166fd1f9dff1856b5904。
- [sim_capture.py](../../../DTEAM_GO2_STANDARD/tools/sim_capture.py)。SHA-256 b9a2647c67137f91a5be4360af3189ac9efe0aeb2059997fde15ec58d3b79d61。
- [sim_interface_probe.py](../../../DTEAM_GO2_STANDARD/tools/sim_interface_probe.py)。SHA-256 b5a2c2a76350bc9c818dbbd0282b48fde7a2afb6dbd59aea5a2585a824cdcf08。
- [sim_result.py](../../../DTEAM_GO2_STANDARD/tools/sim_result.py)。SHA-256 a8fdce67e74e04a182a3cc76e027b943c1536184487c82a10b8749bd436ecc88。
- [r9_d5_monitor.py](../../../DTEAM_GO2_STANDARD/upstream/r9_mujoco_controller_candidate/R9_FREEZE/scripts/r9_d5_monitor.py)。SHA-256 dfa351d023934970c7a72258257ac1b286c6514b348394f35ddb159c1064d7cb。
- [Go2_契約テスト.py](../../../DTEAM_GO2_STANDARD/contracts/Go2_契約テスト.py)。SHA-256 adb32449ef89cede54b290a4b32e5c2ad3d2f66036e1a170d6e176002d44a138。
- [libmujoco.so.3.3.6](../../../DTEAM_GO2_STANDARD/r9_mujoco_cpp/mujoco-3.3.6/lib/libmujoco.so.3.3.6)。SHA-256 b9173509d0c282a9b24b7f5825a40177a9967df0cd6395a9dc39522196e44495。

補助依存には第三部のHumble ROS overlay、go2_contract専用Python環境、Go2固定モデルのmesh、SDK2ライブラリ、Guide Controllerのoverlayも含む。Controllerコミットは2fb5ca67b2b5e7325baca03cb55553c11218dcf8。ビルド・仮想環境の丸ごと複製を配布成果には含めない。

- 正式履歴は [Rev0.6正式試行](../A03_R06/formal/) と [正式結果台帳](../A03_R06/RESULTS.json)。
- 静止P02、初回D-Bus試行、計時生ログは検証用証拠。過去のfixture、Debugコード、失敗履歴は [A02](../A02/) および各A03工程の保存域に留める。
- 当該試行の原画像はDTEAM_GO2_ACTION内で0件。関連が未確認の他工程画像の流用は行わなかった。

[Rev0.6凍結台帳](../A03_R06/IMPLEMENTATION_FREEZE.sha256) · [採用入口・再現案内](REPRODUCTION_GUIDE.md) · [全既存資産保全](INTEGRITY_CHECK.log)
