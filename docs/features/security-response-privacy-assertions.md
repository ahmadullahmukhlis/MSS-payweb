# Add security response privacy assertions

API module: `pyweb.security_response_secret_assertion`.

- `secret_variants(secret,*,encoded=True)`
- `secret_locations(response,secrets,*,encoded=True)`
- `assert_private_response(response,secrets,*,encoded=True)`
- `assert_no_secret_headers(response,secrets,*,encoded=True)`
- `assert_no_secret_body(response,secrets,*,encoded=True)`
- `assert_no_store(response)`
- `assert_sensitive_response(response,secrets,*,encoded=True)`
- `assert_no_secret_redirect(response,secrets,*,encoded=True)`
- `assert_private_batch(responses,secrets,*,encoded=True,maximum=100)`
- `privacy_report(response,secrets,*,encoded=True)`

See regression tests for usage. CI execution pending.
