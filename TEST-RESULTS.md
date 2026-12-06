# Test results — MSS PyWeb 0.4.0a2

Executed December 6, 2026 on Linux with Python 3.13.5.

- `python -m pytest -q`: **61 passed in 53.09s** (52 prior tests, nine added tests, including four parameterized Vite starter tests). Migration rollback assertions updated for migration 0005.
- OAuth authorization-code tests: valid consent, mandatory S256 PKCE, exact redirect matching, scope restriction, code/consent replay rejection, separate token audience, client-scoped revocation and session logout revocation.
- Passkey route orchestration: mocked authenticator enrollment and login, password reauthentication, credential listing and MFA bypass prevention. No real signature verification claim.
- Shared rate limiter: concurrent access from two instances and six threads on file-backed SQLite, window rollover and cleanup.
- Release configuration checker: invalid keys, debug, CORS, file permissions, and a clean synthetic deployment configuration.
- Four Vite starter generation tests: auth widget and API contract included; `node --check` passed for each generated shared API client and widget (eight JavaScript files). These checks are not npm compilation.
- `scripts/integration_services.py` passed against a disposable SQLite database: migration, data, queue, shared rate limit, cache, broadcasts and rollback. PostgreSQL/MySQL/Redis adapters were not live-tested.
- `python -m compileall -q src scripts`: passed.
- `python -m pip wheel --no-deps --no-build-isolation .`: successful wheel build. Wheel installed into an isolated target using preinstalled dependencies; version, Angular project generation, five migrations, release checker and route listing verified from installed package.
- npm registry access: **blocked** (DNS resolution failed for registry.npmjs.org). No frontend or Inertia npm build counted as passed.
- Real Chromium smoke test: **blocked** (`net::ERR_BLOCKED_BY_ADMINISTRATOR` on localhost). No browser or virtual authenticator test counted as passed.
- Optional WebAuthn package unavailable in local environment. Real signatures, browser credentials and all provider connections remain unverified.
- Added CI definitions for npm build/browser matrix, WebAuthn virtual authenticator, PostgreSQL/MySQL/Redis, dependency auditing, packaging and opt-in trusted publishing; none were executed on GitHub in this turn.
- Independent production security audit, complete OAuth conformance, real Stripe/OAuth/AI integration, production load testing and PyPI publication remain outstanding. Prior benchmark was in-process and is not a new production benchmark.

See docs/RELEASE-0.4.0a2.md, docs/THREAT-MODEL.md and docs/NEXT-MILESTONES.md.

## 0.4.0a3 source-layout update

- Prior 0.4.0a2 results above are historical.
- `pytest -q tests/test_template_layout.py`: 13 passed (all ten generator options, including the separate Spring Boot integration; localization, resource routing and invalid template paths).
- Earlier combined starter/framework regression run reached 22 passing tests before the execution timeout; not a completed full suite.
- A wheel build included all 113 template files. External integrations, frontend builds and independent security review are still unverified.
