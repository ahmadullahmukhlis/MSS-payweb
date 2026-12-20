# Add outbound HTTPS origin inspection and restricted request preparation

Ten operations:
- `format_origin`
- `allowed_origins`
- `permits`
- `require_all`
- `restrict`
- `same_origin`
- `origin_report`
- `prepare_request`
- `request_checked`
- `request_many`

Run `python -m pytest -q tests/test_outbound_origin_contracts_20261217.py`. CI pending.

Origin checks are not DNS or network egress protection. Use a trusted client and transport; batch requests can have partial side effects.
