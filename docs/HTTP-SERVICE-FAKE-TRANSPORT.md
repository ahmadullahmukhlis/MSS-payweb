# Strict HTTP client fake transport

Use HttpFake as a context manager around existing ServiceHttp integration tests. Register exact method and URL responses in sequence; unexpected requests fail without network access. Request objects may contain sensitive test headers, so never log real credentials.

Run `pytest tests/test_http_service_fake_transport.py`.
