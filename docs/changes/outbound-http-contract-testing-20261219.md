# Add exact outbound HTTP request expectations and recording transport

- `RequestExpectation`
- `match_request`
- `request_metadata`
- `StrictContractTransport`
- `contract_client`
- `async_contract_client`
- `require_completed`
- `method_counts`
- `require_hosts`
- `json_expectation`

Test: `python -m pytest -q tests/test_outbound_http_contract_testing_20261219.py`. CI pending.

Mock transport only; no network requests. Metadata omits body, query and credential headers. Expected JSON bytes are exact, not semantic matching.
