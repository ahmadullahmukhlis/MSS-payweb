# HTTP retry policy

Use `RetryPolicy().execute("GET", lambda: client.get(url))` with a synchronous HTTP client whose responses expose status_code and close(). Attempts include the first request. Transient status responses are closed before exponential backoff. Non-idempotent methods are not retried by default. Transport exceptions propagate; configure transport timeouts separately.
