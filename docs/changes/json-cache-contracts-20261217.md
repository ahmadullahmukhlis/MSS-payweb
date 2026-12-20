# Add strict JSON cache decoding and typed batch contracts

Ten implemented operations:
- `encode`
- `decode_strict`
- `get_strict`
- `get_object`
- `get_array`
- `contains`
- `get_many`
- `put_many`
- `encoded_size`
- `forget_many`

Run `python -m pytest -q tests/test_json_cache_contracts_20261217.py`. CI pending.

Batch writes are validated before writing but are not atomic.
