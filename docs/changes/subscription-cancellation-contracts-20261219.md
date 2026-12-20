# Add subscription cancellation preparation and authorized provider execution

- `validate_identity`
- `validate_statuses`
- `cancellation_eligible`
- `owned_subscription`
- `cancellation_preview`
- `require_eligible`
- `validate_confirmation`
- `cancellation_result`
- `cancel_confirmed`
- `cancellation_response`

Run `python -m pytest -q tests/test_subscription_cancellation_contracts_20261219.py`. CI pending.

Preview is not a reservation. Provider call is not atomic with local ownership inspection. Use authenticated callers, provider idempotency and webhook reconciliation; confirmation is not authorization.
