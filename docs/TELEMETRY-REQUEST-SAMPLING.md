# Deterministic diagnostic sampling middleware

Register DiagnosticSampling as ASGI middleware and consult sampled.get() in custom diagnostic collectors. Sampling uses server-generated identifiers, exact-path overrides and request-local context. Existing collectors are not automatically filtered; security audit logging must not be sampled.

Run `pytest tests/test_telemetry_request_sampling.py`.
