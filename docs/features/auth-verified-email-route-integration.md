# Add auth verified email route integration

Module: `pyweb.auth_verified_email_dependency`.

- `verification_user_id(user)`
- `verification_status(auth,user_id)`
- `verification_require(auth,user)`
- `verification_dependency(auth)`
- `verification_status_dependency(auth)`
- `verification_status_router(auth)`
- `verification_authorized_status(auth,actor,target,authorize)`
- `verification_protected_handler(auth,handler)`
- `verification_with_policy(auth,authorize)`
- `verification_private_response(auth,user)`

Template rendering, where applicable, assumes trusted templates and HTML text or quoted ordinary attribute contexts; it does not validate URLs or JavaScript contexts. Regression tests provide usage examples. CI execution pending.
