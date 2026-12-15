# Validate completion and embedding response payloads from AI providers

The OpenAICompatible transport adapter validates text content and finite numeric embedding vectors before returning them. This complements the separate CheckedProvider application-level adapter. Invalid response envelopes raise ValueError.
