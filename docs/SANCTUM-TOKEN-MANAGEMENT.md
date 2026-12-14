# Scoped token management

Mount token_router(auth, ScopedTokens(db, allowed), authorize) for authenticated issuance, bounded owner-only listing and revocation. The application policy must explicitly approve actions and requested abilities; issuance still requires a valid parent bearer credential. Raw tokens are returned only once. Prune expired delegates periodically; current ability catalog changes are enforced on access. This is a parent-bounded token service, not indefinite standalone personal access tokens or full SPA session parity.
