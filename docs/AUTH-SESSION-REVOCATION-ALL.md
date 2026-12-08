# Account-wide session and token revocation service

Invoke inside an authorized account security transaction after password changes or suspected compromise. Deletes existing bearer tokens and browser sessions for that account. OAuth grants and concurrent token issuance require separate coordination. No public endpoint is installed.

Run `pytest tests/test_auth_session_revocation_all.py`.
