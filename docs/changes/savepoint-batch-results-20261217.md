# Add savepoint batch outcome reconciliation and strict processing

Ten operations:
- `validate_results`
- `accepted_indices`
- `rejected_indices`
- `batch_summary`
- `accepted_items`
- `rejected_items`
- `require_all_accepted`
- `process_batch_report`
- `process_strict_batch`
- `retry_rejected_batch`

Run `python -m pytest -q tests/test_savepoint_batch_results_20261217.py`. CI pending.
Strict processing rolls back the enclosing savepoint on rejected items, not unrelated changes flushed before it. Retried handlers must be replay-safe.
