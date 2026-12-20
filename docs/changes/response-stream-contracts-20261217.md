# Add bounded stream buffering and byte accounting

Ten operations:
- `validate_budget`
- `remaining_bytes`
- `collect_chunks`
- `collect_async_chunks`
- `stream_manifest`
- `require_length`
- `split_chunks`
- `bounded_chunk_count`
- `observed_chunks`
- `async_stream_manifest`

Run `python -m pytest -q tests/test_response_stream_contracts_20261217.py`. CI pending.

Streaming errors may happen after bytes were sent; buffer before sending if atomic delivery is needed. Byte limits do not cap empty chunks unless a chunk count limit is applied.
