# Handle partial reads and enforce bounded download snapshots before headers

This is bounded in-memory snapshot delivery, not constant-memory streaming. The explicit cap is 64 MiB.

Ten regression cases.

Run `pytest tests/test_storage_stream_download_response.py tests/test_storage_stream_download_response_b64.py`.
