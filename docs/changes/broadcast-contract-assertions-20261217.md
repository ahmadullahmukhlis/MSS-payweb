# Add bounded broadcast stream inspection and assertions

Ten operations:
- `broadcast_rows`
- `broadcast_payloads`
- `broadcast_ids`
- `assert_broadcast_sequence`
- `assert_broadcast_count`
- `assert_broadcast_matches`
- `assert_no_matching_broadcast`
- `assert_broadcast_order`
- `broadcast_checkpoint`
- `assert_unique_broadcast_ids`

Run `python -m pytest -q tests/test_broadcast_contract_assertions_20261217.py`. CI pending.
