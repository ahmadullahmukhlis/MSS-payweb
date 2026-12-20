# Add content-addressed object verification and bounded batch operations

Ten operations:
- `digest_for`
- `verify_content`
- `put_expected`
- `put_text`
- `get_text`
- `metadata`
- `put_many`
- `get_many`
- `copy_to`
- `with_budget`

Run `python -m pytest -q tests/test_content_store_workflows_20261217.py`. CI pending.

Batch writes are sequential; digests do not authenticate content or grant authorization.
