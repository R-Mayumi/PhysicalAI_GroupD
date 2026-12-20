# 依存関係と固定版

| 項目 | 固定版・調達 |
|---|---|
| 第三部 | 「第三部」08fc7d725a66be8d106b6e7fa6c017e6e2f46817の案内に従いD班共有版を使用。Controller build、envs/go2_contract、envs/go2_sim |
| B02/B03 | B02_INTERFACE.schema.json、B03 gateway.py、L05/implementation、nonmotion依存をD班の固定版から受領。local.envで参照 |
| G03 | feature/go2-owner-call 5594d611cc24fc56dcebb58f909f9df4bbe90e7a。Owner Call、Open JTalk |
| G04 | feature/go2-presentation-gui 1247763d575ab5eed52ac0bf8487baabd7622def。GUI、Whisper |
| ROS・表示 | Ubuntu 22.04 WSL2、WSLg、ROS 2 Humble、DDS localhost／Domain 1、MuJoCo C++ 3.3.6、Controller Manager 2.54.4 |
| LLM | Qwen3.5-4B Q4_K_M、GGUF SHA-256 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c |
| ASR・TTS | G04 speech_input.py、Whisper-small CT2 CPU INT8、Open JTalk、WSLg PulseAudio RDPSink |
| 形式計画 | PiTCT 1.0.8、flloat 0.3.0、lark 0.12.0。requirements.lock.txt参照 |
| MCP | Python 3.11以上。G04既存MCP依存に従い、mcp.server.MCPServerとstdioを使う |

固定r1_drive.py SHA-256 6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1。共通Schema SHA-256 cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe。Unitreeメッシュとgo2.xmlは第三部資産から読取り参照する。

    llama-server --model /path/to/model.gguf --alias qwen3.5-4b --host 127.0.0.1 --port 19679 --ctx-size 4096 --parallel 1 --jinja --reasoning off

ノートブックの期待SHA-256は、Gridが182a28d741ca645f87f200f8f7f85326c9a69656d71657999ce9007d9803dc5f、教室が8e32a2294daede6d08e7232c7ebf296c828065cdbfb4a151b0e81875eb60d527。ファイル名はnl2fl_grid.ipynbとnl2fl_classroom.ipynb。許諾済み担当者から受領する。

N02既存値はMCP 2.3.0、jsonschema 4.26.0、faster-whisper 1.2.1、CTranslate2 4.9.2。受領したB02/B03の主依存は [期待SHA-256](DEPENDENCY_ASSETS.sha256) を照合する。

    python3.11 -m venv "$HOME/df-rt-venvs/mcp"
    "$HOME/df-rt-venvs/mcp/bin/pip" install mcp==2.3.0 jsonschema==4.26.0
    python3.11 -m venv "$HOME/df-rt-venvs/asr"
    "$HOME/df-rt-venvs/asr/bin/pip" install faster-whisper==1.2.1 ctranslate2==4.9.2

完全なGUI／音声依存はG03/G04各READMEと既設第三部の依存契約に従う。
