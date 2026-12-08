# API error response contract assertions

Use in integration tests to verify error status and selected response-field redaction recursively. This does not detect secrets embedded inside string values; supplement with dedicated security tests.

Run `pytest tests/test_http_api_error_contract_test.py`.
