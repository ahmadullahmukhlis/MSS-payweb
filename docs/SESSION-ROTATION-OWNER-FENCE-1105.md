# Restrict previous session replacement to the same account

Session creation validates the account identity and restricts previous-token deletion to that same account. Cross-account login transitions must explicitly revoke the old session through the appropriate authorized flow.
