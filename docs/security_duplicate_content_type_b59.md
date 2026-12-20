# Validate content-type header syntax boundaries and size

Existing middleware enhancement; stricter validation may reject malformed legacy inputs. Ten regression cases added.

Run `pytest tests/test_security_duplicate_content_type.py tests/test_security_duplicate_content_type_b59.py`.
