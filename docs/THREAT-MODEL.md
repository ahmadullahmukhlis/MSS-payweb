# Preliminary security review checklist (not an independent audit)

| Surface | Implemented mitigation | Outstanding gate |
|---|---|---|
| Credentials and sessions | Argon2, hashed opaque tokens, expiry, server-side cookies and CSRF, MFA/TOTP and recovery | Full session lifecycle, anti-enumeration, account/IP rate limits, pen test, secure frontend flows |
| Social/OAuth delegation | PKCE, exact callback matching, signed session-bound consent, token scope and expiry, revocation | OAuth conformance tests, account linking and MFA UX, independent review; no OIDC server |
| Passkeys | Optional maintained signature verifier, user-bound expiring challenges, credential ownership | Real dependency/browser tests, user verification and recovery policy, enumeration and concurrent policy changes |
| API and browser | Request validation, no-store for sensitive responses, CORS configuration, template escaping | Set strict CSP and security headers at edge, enforce request-size limits, review CSRF/XSS and SSRF, configure trusted proxies |
| Database/queues | Parameterized SQLAlchemy operations, migrations, lease ownership and job retries | Database concurrency/load, tenant isolation, least privilege, backup/restore, deadlocks, idempotency |
| Billing | Signed webhook, event deduplication, hosted checkout, price allowlist | Verified customer ownership, reconciliation, test-mode Stripe, refund/tax/entitlement flows |
| AI | Explicit tool allowlist and bounded steps, collection partitioning | Tool argument schemas, tenant authorization, prompt injection evaluation, model/output validation, budgets, provider checks |
| Operations | Opt-in allowlist and bearer protected data APIs | Real operator provisioning and role lifecycle; never authorize guessed IDs in an empty public database; audit logs and retention |
| Supply chain | Build and package workflows, dependency audit workflow | Run scans, lock dependencies, SBOM and provenance, protected release process, review third-party packages |

Deploy behind TLS, keep credentials outside source control, restrict databases and admin routes, configure resource limits and monitoring, and establish incident response and vulnerability reporting. Independent review must include the above plus deployment-specific threats. No claims of complete security or PCI compliance are made.
