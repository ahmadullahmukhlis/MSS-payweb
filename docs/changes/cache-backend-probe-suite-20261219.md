# Add cache backend roundtrip probes and readiness reports

- `validate_probe`
- `missing_operations`
- `probe_key`
- `roundtrip_probe`
- `probe_defaults`
- `probe_types`
- `backend_report`
- `probe_backends`
- `unready_backends`
- `require_ready_backends`

Test: `python -m pytest -q tests/test_cache_backend_probe_suite_20261219.py`. CI pending.

Use a dedicated probe namespace. These tests write and delete random keys; no TTL expiry or concurrency guarantees are verified.
