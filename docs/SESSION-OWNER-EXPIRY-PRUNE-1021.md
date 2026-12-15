# Support account-scoped expired session cleanup

Sessions.prune_user removes expired sessions for one trusted account only, preserving valid sessions and all other accounts. The caller must authorize the account-management operation.
