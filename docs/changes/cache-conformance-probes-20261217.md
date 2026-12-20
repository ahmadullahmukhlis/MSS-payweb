# Add cache backend conformance probes and readiness diagnostics

Ten operations:
- `required_operations`
- `probe_key`
- `validate_probe_ttl`
- `probe_value`
- `probe_types`
- `backend_report`
- `probe_backends`
- `unready_backends`
- `require_ready`
- `fleet_report`

Run `python -m pytest -q tests/test_cache_conformance_probes_20261217.py`. CI pending.

Probes perform real writes/deletes on reserved random keys; run only on authorized backends. Not a TTL or concurrency test.
