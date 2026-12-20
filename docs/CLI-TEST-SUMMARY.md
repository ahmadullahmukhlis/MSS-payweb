# Test execution summaries

Use `pyweb test --summary` or `pyweb test:run --summary -- -q` to display a framework heading, outcome, elapsed duration and original pytest exit code. Pytest retains its native passed/failed/skipped counts and diagnostic output. Without `--summary`, the original subprocess output is preserved. Arguments after `--` are passed directly to pytest without a shell. No tests collected is not treated as success.
