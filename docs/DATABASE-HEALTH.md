# database-health

Opt-in APIs in `pyweb.database_health`.

Diagnostic snapshots only, no credentials or database URLs returned. Protect diagnostics with authorization; probes use normal pool acquisition and configured driver timeouts.

- `dialect_name`: `dialect_name(db)=='sqlite'`
- `driver_name`: `driver_name(db)=='pysqlite'`
- `connection_probe`: `connection_probe(db)`
- `probe_latency_ms`: `probe_latency_ms(db)['elapsed_ms']>=0`
- `safe_probe`: `safe_probe(db)['ok']`
- `pool_snapshot`: `'type' in pool_snapshot(db)`
- `transaction_active`: `not transaction_active(session)`
- `nested_active`: `not nested_active(session)`
- `pending_counts`: `pending_counts(session)=={'new':0,'dirty':0,'deleted':0}`
- `identity_count`: `identity_count(session)==0`
- `database_features`: `'insert_returning' in database_features(db)`
- `health_report`: `health_report(db)['connection']['ok']`

Run `python -m pytest -q tests/test_database_health.py`.
