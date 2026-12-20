# Redact optional Basic credentials and sensitive cookie headers in application logs

This filter handles formatted message text only; structured fields, exception tracebacks and upstream logs require separate redaction. Basic and Cookie redaction are opt-in for compatibility.

Ten regression cases added.

Run `pytest tests/test_security_log_filter_credentials.py tests/test_security_log_filter_credentials_b61.py`.
