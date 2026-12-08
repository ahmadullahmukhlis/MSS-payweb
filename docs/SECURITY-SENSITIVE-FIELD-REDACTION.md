# Bounded structured log redaction

Redact explicit sensitive keys recursively before structured logging. This does not detect secrets embedded in arbitrary string values or unexpected field names. Prefer allowlisted log fields and avoid logging entire request bodies.

Run `pytest tests/test_security_sensitive_field_redaction.py`.
