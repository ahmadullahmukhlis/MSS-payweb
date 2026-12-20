# Add validated SSE frames and bounded authorized polling

Ten operations:
- `parse_cursor`
- `validate_stream_settings`
- `encode_event`
- `heartbeat_frame`
- `validate_poll_rows`
- `poll_frames`
- `stream_headers`
- `authorized_frames`
- `checked_stream`
- `strict_sse_router`

Run `python -m pytest -q tests/test_sse_stream_contracts_20261217.py`. CI pending.

Opt-in router replaces, rather than accompanies, the existing router at the same path. Authorization callbacks must be synchronous and thread-safe. Frames already sent cannot be revoked.
