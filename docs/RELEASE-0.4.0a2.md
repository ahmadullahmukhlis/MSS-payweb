# 0.4.0a2 — release engineering and authentication preview

This is an independent alpha, not a Laravel product, a stable release, an OAuth-certified server or a production security audit. It includes all previous source and nine web starter choices. Spring Boot is a separate backend integration; mobile starter kits are not included.

## Upgrade

Back up your database and test a restore. Install the new framework wheel in your application's virtual environment. Copy `docs/upgrade/0005_oauth_grants.py` into the project's `database/migrations/` directory, run `pyweb migrate`, and run project tests. Rollback drops delegated OAuth grants and shared rate-window state. Preserve custom `main.py` and existing frontend code; compare with a newly generated app rather than overwriting your project. The new configuration is opt-in. `pyweb auth:prune` also prunes expired OAuth grants and passkey ceremonies. `pyweb platform:prune` also prunes expired rate-window counters.

## OAuth authorization-code preview

The new opt-in authorization server supports a statically registered public client, authorization code, mandatory S256 PKCE, exact redirect URI, explicit consent, short-lived hashed codes and access tokens, token revocation and a dedicated read-only profile resource. See RFC 6749, RFC 7636 and RFC 9700. It does not implement OIDC, discovery, confidential-client authentication, refresh tokens, dynamic registration, arbitrary scopes, client-credentials grants, consent management or certification. Use a maintained external OIDC provider in production.

Example configuration for a local isolated app:

```dotenv
PYWEB_OAUTH_CLIENTS='{"demo":{"name":"Demo client","redirect_uri":"http://localhost:3000/callback"}}'
PYWEB_SHARED_RATE_LIMIT=true
```

The service needs a generated `APP_KEY` and migrated database. Obtain a browser session with `POST /api/auth/session/login` before opening `/oauth/authorize`; the cookie is SameSite=Strict, so cross-site entry may require signing in on the authorization server and initiating the request there. Supply `response_type=code`, `client_id`, `redirect_uri`, `scope=profile:read`, a client-generated `state`, `code_challenge_method=S256` and a valid `code_challenge`. Consent is session-bound, signed and one-use on approval. The client must independently verify state. Exchange a code at `POST /oauth/token` with URL-encoded form data: `grant_type=authorization_code`, `client_id`, `redirect_uri`, `code`, `code_verifier`. The resulting bearer token is usable only for `/oauth/profile`, not `/api/auth/me` or other privileged routes. Revoke at `/oauth/revoke` with form fields `client_id` and `token`. Delegated access expires no later than the originating session and is removed when that session is revoked. Tokens and authorization codes are stored by hash. HTTPS is required outside localhost. No standards certification or external conformance tests have been performed. Do not enable on sensitive production systems before review.

## Passkey preview

Install the optional dependency from source (`pip install -e '.[passkeys]'`) and set `PYWEB_PASSKEY_RP_ID=localhost`, `PYWEB_PASSKEY_ORIGIN=http://localhost:8000` in an isolated development app. Use a secure matching HTTPS origin outside localhost. Routes under `/api/auth/passkeys` include `POST /enroll/start` and `/enroll/finish` (bearer authentication, password and existing MFA required at enrollment start), `GET /` (credential list), `DELETE /{key}` (reauthentication and owner check), and `/login/start`, `/login/finish` (issue a browser session following successful verification). The browser must use standard WebAuthn creation/request options, decode binary fields and serialize the resulting credential. The optional maintained `webauthn` library validates actual signatures. MFA-enabled accounts cannot substitute a passkey for the existing password-plus-MFA requirement in this preview. Credential enrollment and login are only route-orchestration tested with a stub in this environment. Real browser virtual authenticator verification, account recovery, anti-enumeration improvements and full frontend integration remain release gates. Browser automation is in `scripts/passkey_browser.py` and the browser workflow. Do not enable in production until it passes and is independently reviewed.

## Shared rate limits

`PYWEB_SHARED_RATE_LIMIT=true` switches generated application auth/social/OAuth/passkey limits to shared SQL counters. `SharedRateLimiter` implements a bounded fixed window with atomic updates and hashed keys. Test coverage includes concurrent access on a disposable SQLite database. Run cleanup regularly and configure edge-layer throttling, trusted proxies, request-size limits and account-specific throttles. Fixed-window boundary bursts are possible. Real multi-process PostgreSQL/MySQL behavior remains unverified.

## Web starters

React, Vue, Svelte and Vanilla JS now use a shared browser-only account widget mounted from each native starter. It includes health, sign in, registration, dashboard and logout. Angular, Next.js and Nuxt.js retain native TypeScript starter screens. All seven npm starter builds and browser flows are wired into CI, but not executed locally. Tokens are in memory, not persistent browser storage. HTML/Jinja and REST API are the other two starter choices; Spring Boot is an additional API integration. These demos do not constitute complete Laravel starter-kit parity. Production authentication UI, passkeys, OAuth/MFA UX, SSR and robust session integration require additional work.

## Release engineering

`pyweb release:check` checks local configuration without printing secrets, flags debug mode, missing/invalid encryption keys, unsafe CORS, insecure callback configuration, .env permissions, optional experimental modules and missing npm lockfiles. It is not a security scanner. Newly generated production apps reject missing APP_KEY or enabled debug mode. Existing apps must adopt the guard explicitly. See `THREAT-MODEL.md`.

Workflows cover Python tests, frontend builds and browser flows, Inertia build, virtual WebAuthn, PostgreSQL/MySQL/Redis services, dependency audit and distributable packages. The PyPI workflow is manual, only publishes from a version tag, and requires a protected `pypi` environment and configured PyPI Trusted Publisher. Maintainers must review all release gates first; do not dispatch it until package name ownership and approval are confirmed. No package is published by creating this ZIP. Generated project Dockerfile/CI package installs require a published release or adaptation to use a local wheel.
