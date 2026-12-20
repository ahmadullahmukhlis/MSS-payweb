# Add bounded SSE frames and reauthorized asynchronous stream execution

- `validate_bounded_stream_settings`
- `parse_cursor`
- `event_frame`
- `heartbeat_bytes`
- `prepare_frames`
- `bounded_stream_headers`
- `bounded_stream_frames`
- `stream_response`
- `request_cursor`
- `bounded_sse_router`

Test: `python -m pytest -q tests/test_sse_stream_contracts_20261219.py`. CI pending.

Opt-in router replaces the existing route. Authorization checked per poll; an in-flight poll may finish before revocation is noticed. Malformed frames terminate the stream; proxy and connection limits are separate.
