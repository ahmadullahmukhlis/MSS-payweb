# Database diagnostics

Run `pyweb db:check --table` for connection status, dialect, driver, probe latency, pool metrics and supported RETURNING features. The default `pyweb db:check` JSON output remains unchanged. Both modes return exit code 1 when the connection probe fails. The dashboard does not print connection URLs or credentials and does not perform schema migrations. Regression tests include a real in-memory SQLite connection probe.
