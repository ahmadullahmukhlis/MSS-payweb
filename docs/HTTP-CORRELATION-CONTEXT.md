# Request correlation and response middleware

Register CorrelationMiddleware on Application and access request_id.get() from request-local logging. Incoming identifiers are ignored by default; enable trust only behind a controlled gateway. Identifiers are not authentication credentials.

Run `pytest tests/test_http_correlation_context.py`.
