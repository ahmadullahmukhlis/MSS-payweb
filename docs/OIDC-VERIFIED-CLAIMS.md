# OIDC discovery and verified-claims policy

This policy is only for claims from an ID token whose signature and signing algorithm have already been verified using trusted issuer keys by an OIDC library. It adds issuer, audience, authorized-party, nonce and timestamp checks. It does not implement discovery fetching, signature verification, login, nonce persistence or replay protection. Never pass unverified decoded JWT claims.

Run `pytest tests/test_oidc_verified_claims.py`.
