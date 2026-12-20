# Add notification fanout reporting and explicit retry selection

Ten operations:
- `delivery_names`
- `accepted_channels`
- `failed_channels`
- `delivery_counts`
- `failure_types`
- `all_accepted`
- `require_delivery`
- `retry_failed`
- `merge_attempts`
- `delivery_report`

Run `python -m pytest -q tests/test_notification_delivery_results_20261217.py`. CI pending.
Accepted means the handler returned without exception, not that a recipient received a message. Retry only channels known to be safe to retry.
