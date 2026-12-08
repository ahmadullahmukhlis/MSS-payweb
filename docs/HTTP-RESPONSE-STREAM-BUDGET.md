# Streaming response byte budget

Use with trusted iterators passed to StreamingResponse. Limits bytes yielded, not memory allocated by the source. If exceeded after headers have been sent the stream may terminate rather than return a structured error. Prefer preflight size checks for known-size content.

Run `pytest tests/test_http_response_stream_budget.py`.
