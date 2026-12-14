# Implement bounded OpenAI-compatible streaming text completion

Consume stream_text inside a trusted provider integration. It yields incremental plain-text deltas and requires a stop frame plus DONE for successful completion. Partial output may already have been delivered when an error occurs. No automatic retry, tool execution, multimodal streaming or usage frame support. Use provider timeouts and close the iterator if the browser disconnects.
