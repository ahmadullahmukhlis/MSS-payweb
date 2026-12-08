# HTTP If-Match precondition enforcement

Call before updating an existing resource with an application-generated strong ETag containing no commas. Compare the same revision atomically during the database update to prevent races. Wildcard means any existing representation. This restricted parser is not a general ETag grammar implementation.

Run `pytest tests/test_http_conditional_write_policy.py`.
