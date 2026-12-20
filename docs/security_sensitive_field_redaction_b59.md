# Bound redaction traversal and validate sensitive field inventories

Node-budget exhaustion raises rather than returning a partially redacted payload. Do not log the original payload on redaction failure.

Ten regression cases added.

Run `pytest tests/test_security_sensitive_field_redaction.py tests/test_security_sensitive_field_redaction_b59.py`.
