# Add outbound HTTP header and JSON request matching with bounded expectations

This is a mock transport for isolated tests. JSON matching compares parsed values rather than wire-format bytes; exact query matching is provided separately.

Ten regression cases.

Run `pytest tests/test_testing_httpx_request_contract.py tests/test_testing_httpx_request_contract_b65.py`.
