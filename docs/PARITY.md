# Laravel parity roadmap

Reference: https://laravel.com/php/docs/documentation and https://laravel.com/starter-kits. Independent implementation; Laravel compatibility is a target for developer experience, not a claim of official affiliation, source/API compatibility or equivalent maturity.

| Area | Alpha status / remaining work |
|---|---|
| Installation, configuration, directory structure | Working local installation and generated app key; PyPI distribution, interactive installer and config cache pending |
| Container and providers | Explicit bindings implemented; scoped lifetimes, autowiring, package discovery pending |
| Routing, HTTP, middleware | FastAPI foundation; route resource generator, named URL helpers and route cache pending |
| Validation | Pydantic foundation; Laravel-style validation rules and localized messages pending |
| Errors, logging, exceptions | FastAPI/Python foundation; integrated structured logs and error pages pending |
| ORM | Basic query facade; native SQLAlchemy relationships available; scopes, timestamps, facade soft deletes, eager loading and pagination metadata added; casts, observers and broader Eloquent parity pending |
| Database | Transactions and explicit migrations; model factories/seeders scaffold; autogeneration, locking, database matrix tests pending |
| Auth | Registration, login, me, token logout, Argon2, token expiry; cookie sessions with CSRF, TOTP verification, one-time recovery/verification services added; public recovery flows, MFA enrollment UI/recovery codes, OAuth/passkeys, guard/provider system and independent review pending |
| Authorization | Gate callback; full policies and RBAC adapters pending |
| Hashing, encryption | Argon2 passwords, Fernet encryption/key rotation helper and expiring signatures implemented; deployment key management pending |
| Rate limiting | Local IP limiter; shared/distributed limiter, proxy trust and account-level throttling pending |
| Cache | Local TTL cache; Redis adapter untested; locks, tags, other drivers pending |
| Queues | SQL jobs, leases, crash recovery, transactional enqueue, failed-job retry and counts implemented; heartbeats, batching, chains, distributed backends and Horizon-like dashboard pending |
| Events | Synchronous listeners; async and durable outbox integration pending |
| Scheduler | Local intervals; cron, distributed locks, overlap prevention, time zones pending |
| Filesystem | Local storage and optional S3 adapter (not live-tested); streaming, signed URLs, file upload policies pending |
| Mail/notifications | SMTP text adapter and generator; transport testing, templates, multi-channel notifications pending |
| Views/frontend | Jinja2, Vite starters, Angular/Next/Nuxt TypeScript starters with token-auth demo; basic Inertia server adapter implemented; client integration, full protocol, reactive components, production auth and hosting verification pending |
| Broadcasting | WebSocket echo demo only; authorized channels, presence and distributed pub/sub pending |
| HTTP client | httpx facade; resilience/retry configuration and fakes pending |
| API | OpenAPI and Swagger from FastAPI; resources/serializers, API versioning conventions pending |
| Testing | pytest and integration tests; fakes, factories and browser automation pending |
| Ecosystem | Payments, search, OAuth server, telemetry, job dashboard, admin tools, deployment products and other Laravel ecosystem equivalents are separate future projects |
| AI | OpenAI-compatible provider, embeddings, in-memory vector index and simple RAG added; agents, persistent vector stores and evaluation pending |

## Release gates

1. Stabilize package and CLI API; establish maintainership, licensing and contribution review.
2. Complete secure authentication and production deployment fundamentals.
3. Build ORM/migration features and integration tests for PostgreSQL/MySQL/SQLite.
4. Add durable queues, shared cache, scheduler, notifications, broadcasting and security tests.
5. Complete all major frontend starters and Inertia protocol compatibility; test package installation, frontend builds and browser flows.
6. Add performance benchmarks, CI matrices, documentation and migration guides; conduct independent security review.
7. Publish to PyPI after name availability, package ownership and release signing/review are verified.

No claim of full parity or production readiness until the applicable release gates pass. For scope planning, a small team might target a feature-rich beta in months, and a mature framework in years. Estimates depend on available engineering time and contribution volume.

## 0.3.0a1 additions

Initial feature flags, substring search, local request metrics, explicit package discovery, role checks, notification channels, factories and async events are implemented. These are not full equivalents of Pennant, Scout, Telescope, Passport, Cashier or Horizon. The existing nine web starter kits are preserved. See SERVICES-0.3.md for details and limitations.

## 0.3.0a2 additions

MFA enrollment and single-use recovery codes, Google/GitHub OAuth client (simulated provider tests), CLI provider status and pruning, and schema migration 0003 are implemented. OAuth server, account linking, MFA step-up for social users, passkeys, provider end-to-end tests and frontend security UI remain pending. See AUTH-0.3.0a2.md.

## 0.4.0a1 additions (supersedes earlier pending descriptions)

See PLATFORM-0.4.md for actual code and limitations: SQL cache/leases/scheduler/broadcast polling, persistent exact vector search, bounded agents, authorized operations dashboard, Stripe Checkout/webhook services, passkey ceremony service (optional dependency, unverified cryptography), reactive component service and client generator, React/Inertia starter and protocol subset, static docs, benchmark/browser scripts and package CI. Full production parity, external tests and OAuth authorization server remain incomplete.

## 0.4.0a2 additions

See RELEASE-0.4.0a2.md: experimental public-client authorization-code delegation with PKCE, consent and revocation; passkey API orchestration; shared SQL rate limits; authentication demo for all seven npm starters; deployment checks; external database/browser/dependency audit and manual publishing workflows. These supersede earlier statements that no OAuth server or passkey endpoints exist; they remain preview implementations, not production-ready Laravel equivalents. External checks, complete parity and independent review remain pending.

## 0.4.0a3 additions

Packaged, individually editable application and npm starter templates, expanded application layout, explicit JSON translation catalogs with locale fallback, and named REST resource routes are implemented. Full OAuth/OIDC, distributed services, actual frontend and browser builds, external-service verification and independent security review remain open.
