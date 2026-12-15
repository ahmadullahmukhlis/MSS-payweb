# Add owner-scoped revoke-all-other-browser-sessions operation

The browser-session router now offers POST /account/browser-sessions/revoke-others. It preserves the current active session and all other accounts' sessions. Require an explicit revoke-others policy, existing web authentication and CSRF, and recent password/MFA confirmation in your policy where required. This revokes existing rows, not sessions created concurrently after the deletion.
