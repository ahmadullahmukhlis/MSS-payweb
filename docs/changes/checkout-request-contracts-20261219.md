# Add scoped checkout request preparation and conflict handling

- `prepare_checkout`
- `validate_checkout_request`
- `same_request`
- `request_conflict`
- `prepare_checkout_batch`
- `reserve_checkout`
- `create_authorized`
- `batch_conflicts`
- `checkout_batch_report`
- `require_distinct_requests`

Run `python -m pytest -q tests/test_checkout_request_contracts_20261219.py`. CI pending.

Reservation and provider idempotency semantics depend on the store and provider. Authorize customer ownership and plan before checkout. Batch preparation does not reserve or charge.
