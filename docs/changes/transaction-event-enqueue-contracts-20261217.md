# Add transaction event preparation, routing and bounded enqueue reports

Ten operations:
- `validate_mapping`
- `encode_event`
- `prepare_event`
- `prepare_events`
- `prepared_summary`
- `enqueue_checked`
- `enqueue_report`
- `unmapped_events`
- `handler_events`
- `require_mapping`

Run `python -m pytest -q tests/test_transaction_event_enqueue_contracts_20261217.py`. CI pending.

Caller owns commit/rollback; enqueue is not a delivery guarantee. Batch insertion errors require rollback. Byte limits apply to serialized preparation.
