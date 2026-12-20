# Validate bounded schema contracts before database inspection

- Validate contract mapping
- Reject blank tables
- Reject scalar column strings
- Reject noniterable columns
- Reject duplicate columns
- Reject control characters
- Limit table count
- Limit column count
- Validate schema name
- Snapshot generator-based requirements

Run `python -m pytest tests/test_b68_database_schema_required_tables.py -q`. Acceptance tests added; execution pending CI. Stricter contracts reject malformed inputs.