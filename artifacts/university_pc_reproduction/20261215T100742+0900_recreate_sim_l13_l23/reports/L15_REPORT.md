# L15 Native施工・検収

更新: 2026-12-15T10:53:18.929925+09:00

判定: **PASS**

固定Qwen3.5-4B-Q4_K_M.gguf 2,707,513,696B、SHA 25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c一致。HF rev f9f88ac3e234be915e23811a6d28ea287bdb927e。llama.cpp完全commit 59b716523f1ba73be12a9f0f51eb4c072b7fa523の公式archiveをPAX commentで照合。Ubuntu公式libvulkan-dev/glslc/libshaderc1/spirv-headersは独立prefixへ展開しSHA照合。Release GGML_VULKAN=ON、2 jobsでllama-server構築。Windows DLLなし。

archive内CMakeが親Git repoを版と誤認することを実測し、build-info metadataだけを修正。初回のb10-963777b表示と旧binary試験を保全。採用版の表示はb0-59b716523f1ba73be12a9f0f51eb4c072b7fa523（archiveのrevision countは未知）。推論source/重み/Prompt/APIは不変。

127.0.0.1:19677、alias l06-qwen、ctx4096、threads5、parallel1、GPU99、no-warmup/UI/MCP無効、reasoning-budget0/deepseek。Radeon840Mへ33/33layer、model2571.63MiB、KV128MiB、RS50.25MiB、compute78.02MiB。専用VRAM2GiBと共有GTTを使用。/health,/props,原本strict JSON APIはtemperature0/seed42/max_tokens140/cache_prompt false/enable_thinking false/HTTP80秒。実応答7.396881秒、finish=stop、thinkingなし。搭載2.83秒。Windows同一binary/性能との主張なし、CPU fallback不要。

実LLM+Simulator/Guide同時稼働を含む2247観測のMemAvailable最小5.320789GiB。推論中done markerで停止し、その応答完了後server exit0、所有PID/port回収。証拠: evidence/L15/{preflight,vulkan-01,vulkan-02}/、mailboxes/。

全コマンド索引: evidence/commands.jsonl。期待した拒否exitと実測FAILを分け、試行別stdout/stderr・rawログを保全。
