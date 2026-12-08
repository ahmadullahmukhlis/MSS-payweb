# Application response security contract tests

Use in HTTP integration tests to enforce selected security header requirements. HSTS checks apply to HTTPS production deployments, not local HTTP. This is a test assertion and does not install middleware or prove overall application security.

Run `pytest tests/test_security_api_response_header_contract.py`.
