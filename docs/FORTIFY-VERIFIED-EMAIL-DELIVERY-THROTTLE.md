# Apply account-level verification email throttling and safe delivery failures

Verification email delivery now shares the existing account-level limiter and uniform accepted response. Configure a distributed limiter in production and a reliable mail delivery adapter. A delivery failure is recorded without exposing the verification token or transport details.
