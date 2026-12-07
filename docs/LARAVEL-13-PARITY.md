# Laravel 13 feature coverage

Scope: independent Python equivalents of Laravel's public framework and first-party ecosystem, not PHP API compatibility. Reference: https://laravel.com/php/docs/documentation . Status is a source inventory, not a passing release certification. Review each capability at method and acceptance-test level before declaring parity. Existing modules include preview implementations.

| Area | Existing equivalent | Remaining or incomplete |
|---|---|---|
| Installation, configuration, architecture | scaffold, CLI, config, container, providers | broader package discovery, lifecycle hooks, contracts, facades |
| Routing and HTTP | FastAPI routing, resource routes, middleware, named URLs | model binding, signed URLs, route caching, richer form requests and response helpers |
| Views and frontend | Jinja, nine starter kits, Inertia, reactive components | Blade-equivalent component slots, full Inertia protocol, Livewire state/model binding, file uploads |
| Sessions and CSRF | browser sessions, CSRF checks | flash data, session drivers, session regeneration policies, broader middleware integration |
| Validation and errors | Pydantic and declarative rules | nested wildcards, database rules, custom messages, localization, exception reporting |
| Logging, context and observability | basic metrics and logging | structured contextual logging, trace correlation, exception reporting, Pulse/Telescope equivalents |
| Console, scheduling and concurrency | CLI, local/distributed scheduler | custom command signatures, cron/timezone schedules, overlap rules, subprocesses, concurrency |
| Cache, collections, helpers and strings | local/Redis/SQL cache; collections and string work in PR #28 | cache tags, locks, stale-while-revalidate, remaining collection/string/helper methods |
| Events, broadcasting and queues | events, SQL and Redis broadcasts, WebSocket, batches/chains/cancellation | Redis WebSocket bridge, durable ordering, queue callbacks, failed-job policies, workers/dashboard |
| HTTP client | ServiceHttp | streaming, pooling/concurrent requests, broader testing fakes |
| File storage and images | local, S3, disks | image transformations, additional drivers, signed uploads, visibility |
| Localization, mail, notifications | localization, SMTP, notifications | plurals, template mail, notification routing, multi-channel delivery, testing fakes |
| Security | tokens, sessions, OAuth, social login, MFA, WebAuthn, encryption | OIDC, reset/verification delivery UX, social linking, broader policies and conformance |
| Databases and ORM | SQLAlchemy, migrations, CRUD, pagination, casts, resources, observers, factories | MongoDB adapter, richer relationships, query methods, cursor pagination, global scopes, replication |
| AI | provider, RAG, typed tools, SQL vectors, Qdrant, pgvector | persistent workflows, streaming, MCP, provider-native tools, agent tooling and multimodal support |
| Testing | pytest, HTTP tests, browser/database workflows | comprehensive console/database assertions, fakes, fixture helpers, production benchmarks |
| Deployment | package builds, release check, CI | deployment guides, production server profiling, PyPI and documentation hosting |

## Ecosystem equivalents still required

Cashier Stripe is partial; Paddle is missing. Dusk has browser-test coverage but not its full DSL. Fortify, Passport, Sanctum, Socialite, Pennant, Scout, Horizon, Telescope and Reverb have partial equivalents. Octane is represented only by ASGI deployment. Folio (file routes), Envoy (deployment tasks), Head, Homestead/Sail (local development), Mix (bundling compatibility), Pint (format tooling), Precognition (live validation), Prompts (console interaction), Pulse (monitoring), Valet (local serving) and agent-oriented Boost/Converse/MCP/Agent Kit capabilities require explicit Python-native acceptance criteria. Product-specific hosted services are not automatically part of an independent framework.

Each item must have code, documentation and tests, with external integrations verified in CI. Independent security review and maintainer-authorized publishing remain release gates. Update this inventory after each verified module; do not label a feature complete solely because a similarly named class exists.
