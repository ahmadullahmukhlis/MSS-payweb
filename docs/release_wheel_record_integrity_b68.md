# Stream wheel RECORD verification with strict path and policy checks

- Stream multi-chunk member hashes
- Support archive directory entries
- Bound RECORD bytes
- Validate budget types
- Enforce member count
- Enforce aggregate bytes
- Reject noncanonical member aliases
- Reject directory RECORD references
- Reject malformed CSV records
- Detect checksum mismatch

Run `python -m pytest tests/test_b68_release_wheel_record_integrity.py -q`. Acceptance tests added; execution pending CI.