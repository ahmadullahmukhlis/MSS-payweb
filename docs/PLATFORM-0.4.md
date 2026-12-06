# Platform services — 0.4.0a1

This release is independent of Laravel and is still alpha. All APIs below are library implementations; availability does not imply complete Laravel package parity. New apps have migration 0004 and shared cache/broadcast services registered. Existing projects should back up their database, install this release, copy `docs/upgrade/0004_platform_services.py` into `database/migrations/`, and run `pyweb migrate`. Update `main.py` explicitly if you want generated application wiring; do not overwrite custom application files. Rollback removes new service tables and their data.

## Shared SQL services

```python
from pyweb import DatabaseCache, BroadcastBus, DistributedScheduler
cache = DatabaseCache(db, namespace='app')
cache.put('example', {'status': 'ok'}, ttl=120)
bus = BroadcastBus(db)
bus.publish('orders', {'id': 123})
scheduler = DistributedScheduler(db)
scheduler.every('cleanup', 60, cache.prune)
```

To use the distributed scheduler in a generated app, replace `app/schedule.py` with a module that constructs `DistributedScheduler(Database(Settings.load().database_url))`, registers named jobs and exposes `scheduler`. `pyweb schedule:work` calls its `work()` method. Cache and leases use SQL; PostgreSQL recommended, multi-process load and MySQL/PostgreSQL tests remain required. Time-slot scheduling is at-most-one claim per slot, not exactly-once completion; a crashed job may be missed. Use idempotent handlers. Broadcasts are durable SQL polling, not WebSocket pub/sub. Authorize each channel when exposing them:

```python
from pyweb.distributed import broadcast_router
app.include_router(broadcast_router(bus, auth.current_user,
    lambda user, channel: channel == f'user-{user["id"]}'), prefix='/api')
```

Poll with `GET /api/broadcast/user-1?after=0` using a bearer token and persist the last event ID. A production real-time transport needs additional delivery guarantees and testing. Run `pyweb platform:prune` to clear expired cache/leases and day-old broadcasts.

## Operations dashboard

Set `PYWEB_OPERATOR_IDS` to comma-separated **existing, verified operator user IDs** in `.env`, restart, and visit `/api/operations`. Never pre-authorize IDs in an empty public database; a new registrant could claim the first account. The HTML shell contains no sensitive data. Each API endpoint requires a valid bearer token and membership of the explicit allowlist. The dashboard lists recent job metadata, counts, failed-job retry and local aggregate route timings. It never exposes job payloads, raw request content or token values. Metrics are per process; no persistent multi-worker telemetry or Horizon/Telescope feature parity yet. The local HTML UI is intentionally opt-in.

## Inertia and reactive components

```sh
pyweb inertia:install
cd inertia-demo
npm install
cd ..
pyweb inertia:build
pyweb serve
```

Open `/inertia`. The separate React starter uses the official client package and includes two navigable pages. The server supports initial HTML, JSON visits, asset version mismatch and partial data requests. The client npm build is unverified; forms, SSR, encrypted history and complete protocol conformance remain pending.

```sh
pyweb components:install
```

This creates `public/pyweb-components.js`, a browser helper that mounts trusted server-rendered markup. Serve the file via your static hosting configuration. Build components using `pyweb.reactive.Components`: register a name, a trusted Jinja template, a user-scoped state loader and explicitly registered action handlers paired with Pydantic input models. Mount `components.router(auth.current_user)` under `/api` and always supply an authorization callback. See `tests/test_platform.py` for a working API example. The client calls `mountComponent(element, 'counter', () => token)`, then `refresh()` and `action('set', {value: 3})`. Never use untrusted templates or unescaped HTML. This is a small reactive component system, not full Livewire compatibility. Browser verification remains pending.

## Billing

`StripeCheckout` uses hosted Checkout, a server-side price allowlist and caller-supplied idempotency keys. Resolve the customer and subscription IDs from your own authenticated ownership mapping; never trust user-supplied IDs. `StripeWebhooks` verifies timestamped signatures, limits payload size, records processed events transactionally and projects subscription state. Same-second out-of-order events require reconciliation; this is not an authoritative billing ledger or a complete Cashier equivalent. Opt in to `webhook_router(StripeWebhooks(db, secret))`. Use Stripe test credentials and sandbox tests before any live payments. Invoice, tax, refund, entitlement, reconciliation, multi-provider and lifecycle workflows require further work.

## Passkeys

Install `mss-pyweb[passkeys]` from this local source with `uv pip install -e '.[passkeys]'` or pip. `pyweb.passkeys.Passkeys` delegates cryptographic verification to the optional `webauthn` package and stores one-time, expiring, user-bound challenges and credential public keys. Enrollment and login options plus response verification are library methods. **No public endpoint is enabled**: the integration must bind ceremonies to the authenticated browser, require recent password/MFA authentication for enrollment, apply rate limits, preserve account MFA policy, issue sessions only after successful verification, and implement credential deletion/recovery. The dependency could not be installed in this environment; challenge storage/replay behavior was tested, actual WebAuthn verification and browser authenticator flows were not. Do not enable in production. The existing Google/GitHub clients remain available; a Passport-style OAuth authorization server is not implemented. Prefer a maintained external OIDC provider until a proper authorization server is integrated and tested.

## AI

`PersistentVectorIndex(db, collection='docs', dimensions=3)` stores normalized embeddings in SQL with collection isolation and exact cosine similarity; it is a bounded local/SQL vector index, not a pgvector or dedicated vector-database integration. Use `RAG(provider, index)` from `pyweb.ai`. `Agent(provider, {'lookup': trusted_read_only_tool}, max_steps=4)` uses a bounded JSON tool protocol. Only registered tools are invoked, but the application must enforce argument schema, tenant scope, timeouts and read-only access. Real provider credentials, production evaluation, vector scalability and durable agent execution are unverified.

## Documentation and packaging

From the framework directory, `python -m http.server 8080 --directory docs/site` serves the bundled documentation website locally. `scripts/browser_smoke.py` runs a real Chromium smoke test when browser policy permits local access. `scripts/benchmark.py --requests 500` measures local TestClient latency and throughput, not production traffic. Workflows build web starter kits, the Inertia client and distributable packages; they must run in CI with registry access. Publishing to PyPI requires verified ownership of the package name, a verified maintainer account and explicit publication review. No live publication is attempted by the build workflow.
