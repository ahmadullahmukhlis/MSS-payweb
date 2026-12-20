# Add replay safety decisions and bounded retry policy evaluation

Ten operations:
- `validate_method`
- `safe_method`
- `mutation_method`
- `idempotency_required`
- `checked_decision`
- `decision_report`
- `retry_allowed`
- `require_retry`
- `batch_decisions`
- `retry_summary`

Run `python -m pytest -q tests/test_retry_method_policy_contracts_20261217.py`. CI pending.

A provider guarantee must be independently established; this policy does not make a mutation idempotent.
