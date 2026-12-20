# Add cache expiry planning and bounded batch dispatch

Ten operations:
- `ttl_bounds`
- `sample_ttl`
- `with_spread`
- `put_sampled`
- `put_many`
- `put_with_ttls`
- `get_many`
- `forget_many`
- `expiry_window`
- `ttl_samples`

Run `python -m pytest -q tests/test_jittered_cache_expiry_20261217.py`. CI pending.
Batch writes are sequential, not atomic.
