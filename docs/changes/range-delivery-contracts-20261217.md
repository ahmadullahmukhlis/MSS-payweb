# Add bounded range delivery and conditional download operations

Ten implemented operations:
- `validate_span`
- `parse_bounded_range`
- `range_intersection`
- `range_contains`
- `split_range`
- `parse_content_range`
- `range_request_header`
- `remaining_range`
- `read_exact_range`
- `download_headers`

Run `python -m pytest -q tests/test_range_delivery_contracts_20261217.py`. CI pending.
