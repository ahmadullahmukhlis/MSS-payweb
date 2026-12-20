# Add strict typed job preparation and validation workflows

- `validate_schema`
- `parse_job`
- `serialize_job`
- `schema_fields`
- `required_fields`
- `strict_handler`
- `validate_batch`
- `schema_report`
- `dispatch_typed`
- `register_typed`

Test: `python -m pytest -q tests/test_typed_job_schema_contracts_20261219.py`. CI pending.

Pydantic schema controls extra fields and serialization. Strict typing is not authorization; do not serialize secrets.
