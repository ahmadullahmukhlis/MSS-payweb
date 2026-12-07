# process-diagnostics

Opt-in APIs in `pyweb.process_diagnostics`.

Local process diagnostics only; protect operational reports with authorization. Disk usage is a point-in-time filesystem snapshot.

- `python_version`
- `implementation`
- `platform_name`
- `machine_name`
- `process_id`
- `parent_process_id`
- `cpu_count`
- `monotonic_ms`
- `disk_total`
- `disk_free`
- `disk_used_percent`
- `runtime_report`

Run `python -m pytest -q tests/test_process_diagnostics.py`.
