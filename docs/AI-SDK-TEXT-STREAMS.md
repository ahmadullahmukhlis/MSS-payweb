# Add bounded OpenAI-compatible text streaming with truncation detection

StreamingProvider extends OpenAICompatible and yields text fragments from a single-choice Chat Completions-compatible event stream. Enforces raw-byte and line limits, disables redirects, rejects compressed responses and tool deltas, and detects streams that end without [DONE]. Consume or explicitly close the generator so the HTTP response is released. The adapter does not execute tools or provide multimodal streaming. Provider integration tests are still needed.
