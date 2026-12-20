# Add preflight validation and optional required connection readiness policy

- Default strict readiness
- Optional connection health
- Required failure detection
- Generator support
- Reject scalar names
- Reject duplicates
- Reject blank names
- Reject unknown required names
- Reject scalar required inventory
- Bound connection count

Run `python -m pytest tests/test_b69_database_connection_readiness_matrix.py -q`. Tests added; execution pending CI.
