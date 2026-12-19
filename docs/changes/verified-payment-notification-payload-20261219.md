# Add verified payment-action event projection and delivery admission checks

- `validate_verification_clock`
- `is_payment_action_event`
- `validate_notification_payload`
- `project_action_event`
- `verified_action_payload`
- `notification_key`
- `notification_metadata`
- `delivery_eligible`
- `checked_notification_handler`
- `notification_report`

Test: `python -m pytest -q tests/test_verified_payment_notification_payload_20261219.py`. CI pending.

Use verified_action_payload on signed input. The opt-in checked handler expects trusted queued data; delivery callback must deduplicate by event ID. No secrets returned.
