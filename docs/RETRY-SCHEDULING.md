# retry-scheduling

Opt-in APIs in `pyweb.retry_scheduling`. Numeric validation rejects binary floats; text normalization can change meaning and must not be used blindly for identifiers; retry policy does not establish operation idempotency.

- `fixed_delay`
- `linear_delay`
- `exponential_delay`
- `fibonacci_delay`
- `full_jitter`
- `equal_jitter`
- `retry_delays`
- `total_delay`
- `within_budget`
- `remaining_budget`
- `retryable_status`
- `retry_after_seconds`

Run `python -m pytest -q tests/test_retry_scheduling.py`.
