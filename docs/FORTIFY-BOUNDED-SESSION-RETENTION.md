# Add bounded expired browser session maintenance

Use this internal maintenance helper for periodic expiry cleanup in small transactions. It rechecks expiration at deletion and returns only counts. No active sessions are deliberately revoked.
