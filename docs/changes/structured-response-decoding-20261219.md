# Add bounded strict JSON decoding and structured completion workflows

- `validate_schema`
- `schema_bytes`
- `decode_object`
- `decode_structured`
- `encode_structured`
- `schema_message`
- `prepare_messages`
- `complete_checked`
- `completion_report`
- `decode_batch`

Test: `python -m pytest -q tests/test_structured_response_decoding_20261219.py`. CI pending.

Strict JSON parsing and Pydantic validation do not prove factual correctness; schema budgets are measured after generation.
