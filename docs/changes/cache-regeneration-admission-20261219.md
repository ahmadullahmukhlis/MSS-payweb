# Add validated cache regeneration requests and bounded warming

- `validate_key`
- `validate_options`
- `load_checked`
- `load_authorized`
- `prepare_loads`
- `warm_many`
- `warm_authorized`
- `warm_report`
- `require_warmed`
- `loader_scope`

Test: `python -m pytest -q tests/test_cache_regeneration_admission_20261219.py`. CI pending.

Lease must outlive the loader; timeouts may come from the callback itself. Batch writes are not atomic.
