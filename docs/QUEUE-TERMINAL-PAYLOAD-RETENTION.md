# Queue terminal payload redaction workflow

Use an operator-reviewed cutoff and dry-run before redacting standalone completed or cancelled jobs. Preserves job metadata and never redacts failed, grouped or active jobs. The cutoff uses availability time, not completion time; do not treat it as a guaranteed minimum post-completion retention period. Backups and attempt-history records need separate policies.

Run `pytest tests/test_queue_terminal_payload_retention.py`.
