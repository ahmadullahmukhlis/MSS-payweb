# Revoke standalone personal credentials when MFA is enabled

Enabling MFA now revokes standalone scoped personal tokens in the same database transaction as browser-session and bearer-token revocation. Applications without the optional token table retain their existing behavior. Other accounts remain unaffected. This does not retroactively cancel requests that already passed authentication.
