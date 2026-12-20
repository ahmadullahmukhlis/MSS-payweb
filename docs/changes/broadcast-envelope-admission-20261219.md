# Add strict event envelope budgets and authorized batch publication

- `validate_strict_name`
- `encode_strict_envelope`
- `prepare_event`
- `event_digest`
- `prepare_events`
- `publication_summary`
- `publish_strict`
- `publish_strict_authorized`
- `publish_strict_batch`
- `event_report`

Test: `python -m pytest -q tests/test_broadcast_envelope_admission_20261219.py`. CI pending.

Batch authorization is preflight, publication is not atomic; payload budgets are measured after serialization.
