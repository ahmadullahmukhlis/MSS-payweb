# Remaining release gates after 0.4.0a1

- Complete OAuth authorization-server integration, explicit account linking, social MFA step-up, frontend recovery flows; live Google/GitHub tests. Passkey service code exists but dependency, endpoint orchestration and real authenticator tests are pending.
- Complete Inertia protocol coverage and client build/browser flows; reactive component lifecycle, state management and browser tests.
- Production queue and telemetry dashboards: multi-worker aggregation, retention, alerts, heartbeats, secure operator roles.
- Real Stripe test-mode integration, account ownership, payment reconciliation, billing lifecycle, refunds, tax and entitlement workflows.
- Multi-process PostgreSQL/MySQL/Redis tests, distributed rate limiter, real-time channel/presence transport, scheduler reliability and load tests.
- AI provider evaluation, scalable vector backend, tool schema validation and durable agents.
- Compile all seven npm starter kits and the Inertia example; exercise authentication and navigation for every web option in browser CI.
- Independent production security audit, dependency scan, threat model, deployment and load benchmarks.
- Expand static docs into full API and contribution documentation, verify package name ownership, review and publish to PyPI.

Current release includes implementations in each major area except a full OAuth authorization server. It is not 100% complete. All nine web starter options remain. Mobile starter kits remain excluded.

## Update after 0.4.0a2

Authorization-code delegation and passkey routes now exist as opt-in previews, and all seven npm starters include basic authentication screens. Shared rate limiting and release configuration checks are implemented. External-service CI, virtual-authenticator CI, frontend browser CI and dependency auditing are configured but unexecuted here. All other scope and independent production review requirements remain open. See RELEASE-0.4.0a2.md and THREAT-MODEL.md. Do not interpret these additions as full Laravel package parity or readiness to publish a stable version.
