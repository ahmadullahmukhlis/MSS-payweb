# Add subscription revision replay and conflict detection

- `validate_event`
- `event_decision`
- `decode_event`
- `encode_event`
- `replay_events`
- `replay_report`
- `revision_gaps`
- `require_contiguous`
- `replay_subscriptions`
- `state_changes`

Test: `python -m pytest -q tests/test_subscription_revision_replay_20261219.py`. CI pending.

Replay is in-memory and does not authenticate webhooks. Contiguous revision checks apply only to sources with consecutive revisions, not event timestamps.
