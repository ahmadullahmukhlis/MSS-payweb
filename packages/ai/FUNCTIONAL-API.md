# AI SDK functional APIs

Import `stream_text`, `CompletionResult`, `complete_with_usage`, `speech`, `transcribe`, `generate_png`, `CachedEmbeddings`, `EmbeddingCache`, `complete_with_fallback` directly from `mss_pyweb_ai`.

Use complete_with_usage for provider-reported token counts; stream_text for incremental text; speech, transcribe and generate_png for opt-in media. Media operations transmit data to the configured provider and may incur charges. CachedEmbeddings uses a configured cache backend; EmbeddingCache is process-local. Configure a separate cache namespace per tenant/model and authorize each provider before fallback. Live provider and wheel verification are required.
