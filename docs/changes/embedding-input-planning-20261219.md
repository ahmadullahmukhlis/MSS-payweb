# Add UTF-8 embedding admission and bounded batch preparation

- `validate_byte_budget`
- `input_bytes`
- `require_input`
- `remaining_budget`
- `split_input`
- `prepare_batch`
- `batch_report`
- `embed_checked`
- `embed_batch`
- `embed_authorized`

Test: `python -m pytest -q tests/test_embedding_input_planning_20261219.py`. CI pending.

Byte budgets do not represent token limits; splitting preserves Unicode characters but may split words. Provider calls are sequential and not atomic.
