# Fortify-inspired account workflows

Mount the router explicitly:

    from pyweb.fortify import fortify_router, verified_dependency
    from pyweb.distributed import SharedRateLimiter
    app.include_router(fortify_router(auth, deliver, limiter=SharedRateLimiter(db, namespace="account")), prefix="/api")

The trusted synchronous deliver(email, purpose, token) adapter must deliver action tokens securely through email. Do not return or log raw tokens. Configure HTTPS, proxy request limits and trusted proxy handling. Delivery errors and timing differences may expose account existence; use a durable asynchronous delivery adapter and review enumeration protections. The callback and its delivery infrastructure are application-owned.

Endpoints support password recovery and reset, email verification, security status, password change, revocation of browser sessions and bearer tokens, and MFA disable with reauthentication. Reset does not disable MFA. Existing OAuth grant revocation relies on session foreign keys. The application must review all other credential types and revocation requirements. Use verified_dependency(auth) to gate verified-only routes.

Tests: python -m pytest -q tests/test_fortify.py. External mail delivery, account-level abuse controls, frontend screens and concurrency/security review are not verified.
