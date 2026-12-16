# 固定依存・取得台帳

| 資産 | N02固定と対象PCでの扱い |
|---|---|
| 第三部Native | Ubuntu 24.04.5、Conda ROS 2 Humble、Python 3.10.13、GCC 13.3、Controller Manager 2.54.4。既存Workspaceと同じ Conda prefix／overlayを確認する。N02のAPT ROSはN02検証上の構成。 |
| DDS | シミュレーションDomain 1、専用user/PID/network namespace、loのみ、IPv4/IPv6外部経路なし。第四・第六部の採用スクリプトはrmw_fastrtps_cppかつ明示Fast DDS XMLの指定を解除してlocal-only既定を用いる。第五部は第三部のprofile XMLを参照。対象PCで同一RMWがロードできることを実測する。 |
| Controller・SDK2 | 第三部の Guide Controller 2fb5ca67b2b5e7325baca03cb55553c11218dcf8、固定SDK2 C++、既存Controlメッセージ、unitree_go等のoverlay。ビルド成果物のパスとABIは対象PCで記録。 |
| 共通Schema | 第三部 contracts/Go2_共通インターフェース.schema.json、SHA-256 cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe。Draft 2020-12、N02 jsonschema 4.23.0。契約は提案版でENV-09 BLOCKED。 |
| 距離技能 | 第三部 tools/r1_drive.py、SHA-256 6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1。Native側の配置・同一性を確認。変換や差分がある場合は理由を照合し、別実装として検収する。 |
| 観測Simulator | 第四部専用のC++観測ソースを同梱。MuJoCo C++ 3.3.6（ヘッダ、lib、simulateソース）、Unitree SDK2 CMake package、Boost program_options、GLFW、yaml-cpp、fmt、C++17、CMake、pkgのヘッダを再利用または対象PC上で取得。 |
| 第五部 | MuJoCo Python 3.17.0、同じPython環境のNumPy 2.2.6、glfw 2.11.0、PyOpenGL 3.1.10。ROS側はConda ROSのABIに対応するPythonと同じprefixのNumPyを使う。N02 APT側NumPy 1.21.5をNative環境へ強制しない。 |
| 共通計測 | Bash、Python、coreutils、util-linux（unshare, setsid）、iproute2（ip, ss）、procps、ローカル描画のGLFW/OpenGL、ROS 2 launch／controller_manager、loopback DDS採取環境。権限やAppArmorにより隔離が成立しない場合は運動段階をBLOCKEDとする。 |

各ZIPの EXTERNAL_ASSETS.tsv にN02で参照したファイルとSHA-256を示す。C++バイナリ・ROS overlay・venvは対象PCの既存第三部またはNativeビルドを利用する。N02バイナリのSHA値は出所照合用。対象PCの再ビルドは別のSHAを取得する。ソース原本、Schema、技能、Scene等は凍結値と照合する。

## 推論モデルとサーバー

- モデルは Qwen3.5-4B-Q4_K_M.gguf、2,707,513,696 bytes、SHA-256 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c。N02の保存先は C:/Users/SPIC/.lmstudio/models/lmstudio-community/Qwen3.5-4B-GGUF/Qwen3.5-4B-Q4_K_M.gguf。取得候補は [LM Studio変換版](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF)。配布元の参照が更新され得るため、期待SHA-256を固定し不一致なら採用を保留。画像用mmprojは使わない。
- N02は LM Studio llama.cpp Windows Vulkan AVX2 extension 2.86.0 の llama-server.exe。実機ファイルの表示は 1.1.0-dev build 1 / commit 59b7165、MSVC 19.44.35230.0 x64。Windowsバイナリ・DLL・モデル本体は外部依存。
- Nativeビルド候補は [llama.cpp 59b7165](https://github.com/ggml-org/llama.cpp/commit/59b7165)。拡張パッケージとの同一性は別途確認。対象PCで実際の完全SHAとビルドフラグを記録する。Vulkan候補は CMake Release、-DGGML_VULKAN=ON、llama-server target、Vulkan loader/headers、glslc、Mesa RADV。CPU版はVulkanを使えない場合の別条件として記録。
- 採用値は 127.0.0.1:19677、alias l06-qwen、context 4096、threads 5、parallel 1、gpu layers 99、no-warmup、UI/MCP proxy無効、reasoning-budget 0 / reasoning-format deepseek。HTTPは /health、/props、/v1/chat/completions。temperature 0、seed 42、max_tokens 140、cache_prompt false、enable_thinking false、strict JSON Schema、HTTP 80秒。Native環境で実際のCLI対応と遅延・メモリを測る。未完応答やAPI不適合の分類は原本出力を保存して行う。

## 配布境界

Unitree MuJoCo 1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7dのGo2 mesh 16点を両ZIPでGit blobの実バイトと照合した。適用されるBSD-3-Clause通知を収録し、C++ソース内のjoystick・lodepng通知を保持した。第三部バイナリ、契約原本、Windows DLL、GGUF、個別の非公開資産は外部参照のままとする。第三者の再配布条件が未確認な資産は外部取得とし、D班内での再配布・公開範囲は既存の承認に従う。

## 取得元の確定情報と大学PCの現況

- GGUFは配布元APIの固定rev f9f88ac3e234be915e23811a6d28ea287bdb927eでLFS SHA-256と容量の一致を確認した。[固定GGUF](https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/blob/f9f88ac3e234be915e23811a6d28ea287bdb927e/Qwen3.5-4B-Q4_K_M.gguf)
- Windows llama-server.exe は21,688 bytes、SHA-256 97e90fb59b1bfa5a4922f654aab1130f3e5b09429d1dc9f06ef39c9b8f61b23c。配布元extensionにはggml/CPU/Vulkan・llama・server実装とMSVCランタイムのDLLが含まれる。LinuxでWindows DLLを再利用しない。
- SDK2 C++固定 b7fec6020eb93d4c059a6edf19905e12a75a8d3d、Unitree ROS2固定 668d1ec5a05d1c38d3306bdca7d59f2ba3581a88。大学PCでは既存のGlfw 3.3.6、yaml-cpp 0.7、Boost 1.78、fmt 9.1、Eigen 3.4を確認済み。原報告でVulkan開発ヘッダ・ローダーリンク・glslcは未充足。RADVの実行時照会は成立。
- N02契約Pythonのjsonschema直接関連は attrs 26.1.0、jsonschema-specifications 2025.9.1、referencing 0.37.0、rpds-py 0.30.0、typing-extensions 4.16.0。既存の大学PC契約環境から19/19を再実行して組合せを確認する。
- [大学PC固定報告](https://github.com/R-Mayumi/PhysicalAI_GroupD/blob/963777b5369a547a5655d727f671dd1d19583d01/docs/university_pc_reproduction/UNIVERSITY_PC_REPRODUCTION_REPORT.md) は配布検収器でΔX 0.503088 / 0.512475 mを報告。原報告のL10 FAIL、L12 BLOCKEDは当時の絶対座標解釈と班承認の条件付きで記録されている。本移植指示の距離指標は始点基準ΔX。過去表を上書きしない。
