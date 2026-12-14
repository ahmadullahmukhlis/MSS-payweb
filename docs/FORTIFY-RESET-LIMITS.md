# Enforce account-level password reset throttling and generic delivery failures

The password-reset workflow now checks a normalized-email throttle before lookup, in addition to the existing request-IP throttle. Provide account_limiter to configure an independent limit; use a shared production store for multi-worker deployments. A denied account limit returns the same 202 body, and mail delivery exceptions are logged without credentials or addresses. This reduces enumeration signals but does not guarantee constant-time behavior.
