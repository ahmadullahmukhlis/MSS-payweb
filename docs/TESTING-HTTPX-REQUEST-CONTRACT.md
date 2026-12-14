# HTTP client request contract regression harness

Use an explicit outbound request sequence in synchronous HTTPX tests without real network requests. This validates methods and paths only, not origins, headers or request bodies. Intended for single-threaded test cases.

Run `pytest tests/test_testing_httpx_request_contract.py`.
