# Add detailed HTTPX request matching and verification transport

Ten operations:
- `RequestContract`
- `validate_contract`
- `contract_mismatches`
- `assert_contract`
- `validate_contracts`
- `DetailedContractTransport`
- `verified_client`
- `assert_no_outbound`
- `remaining_contracts`
- `assert_completed`

Run `python -m pytest -q tests/test_outbound_request_contract_tests_20261217.py`. CI pending.

Use only in tests; matching is exact and ordered. No network traffic is performed by the mock transport.
