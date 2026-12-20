# Add invoice transition inspection and optimistic revision contracts

Ten operations:
- `known_states`
- `allowed_targets`
- `can_transition`
- `is_terminal`
- `state_report`
- `require_state`
- `plan_transition`
- `apply_transition`
- `transition_or_conflict`
- `matches_revision`

Run `python -m pytest -q tests/test_invoice_transition_contracts_20261217.py`. CI pending.
These helpers use optimistic revisions; transitions do not themselves initiate or confirm a provider payment.
