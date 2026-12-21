# Add security cookie lifecycle contract

API module: `pyweb.security_cookie_lifetime_policy`.

- `validate_age(lifetime,age)`
- `cookie_age_remaining(lifetime,issued_at,now,age)`
- `cookie_expired(lifetime,issued_at,now,age)`
- `cookie_renewal_due(lifetime,issued_at,now,age,*,within=60)`
- `cookie_lifetime_with_maximum(lifetime,maximum_age)`
- `cookie_issue_until(lifetime,response,value,*,now,deadline)`
- `cookie_lifetime_report(lifetime)`
- `issue_cookie_batch(response,entries)`
- `clear_cookie_batch(response,lifetimes)`
- `cookie_rotate(lifetime,response,value,*,age,authorize)`

See regression tests for usage. CI execution pending.
