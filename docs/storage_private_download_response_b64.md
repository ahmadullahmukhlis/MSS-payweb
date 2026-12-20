# Add optional bounded private downloads and strict attachment names

Bounded mode buffers up to the configured size before response headers; legacy unbounded streaming remains available. Authorization is checked before reading.

Ten regression cases.

Run `pytest tests/test_storage_private_download_response.py tests/test_storage_private_download_response_b64.py`.
