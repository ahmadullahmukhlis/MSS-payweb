# MSS PyWeb — v0.4.0a3

An independent MIT-licensed Laravel-inspired Python web framework, intended as a contribution to the wider Laravel developer community. Not an official Laravel project. This is an executable alpha, not a full Laravel replacement or production-ready security framework.

## New in 0.4.0a3

The application skeleton and seven npm starter kits are now individually editable, packaged source templates under `src/pyweb/templates`. The HTML and API options use the shared application skeleton. Spring Boot remains a separate backend client integration. New projects contain bootstrap, language catalogs, resources, exception and command directories and framework storage. `Translator` supports JSON catalogs, locale fallback and named parameters; `Router.resource` registers named REST controller actions. See [source layout](docs/SOURCE-LAYOUT.md).

## New in 0.4.0a1

Shared SQL cache/leases, scheduled job claims, authenticated broadcast polling, persistent exact vector search, bounded AI agents, opt-in queue and request-metrics dashboard, signed Stripe webhook and Checkout adapters, reactive component service and browser client, React/Inertia example, optional passkey ceremony service, a static documentation site, browser/packaging CI, and a benchmark script. These are alpha implementations. Read [platform documentation](docs/PLATFORM-0.4.md) and [remaining milestones](docs/NEXT-MILESTONES.md) before use.

## Install from source (Ubuntu / macOS)

Prerequisites: Python 3.11+, `uv` (or pip), Node.js/npm for JavaScript frontends. Use Node.js 22.12+ for Angular, Next.js and Nuxt (Node 24 recommended). No global frontend CLI is required. All commands run locally; the framework is not published to PyPI.

From the extracted framework directory:

```bash
uv venv
source .venv/bin/activate
uv pip install -e '.[test]'
pyweb --version
pyweb list
python -m pytest -q
```

Without uv: `python3 -m venv .venv`, activate it, then `python -m pip install -e '.[test]'`.

## Create an application

Keep the framework virtual environment active. Choose a project directory outside the framework repository if desired.

```bash
pyweb new demo --frontend react
cd demo
pyweb migrate
pyweb route:list
pyweb test
cd frontend
npm install
cd ..
pyweb dev --with-frontend
```

The API runs at http://127.0.0.1:8000; Vite normally runs at http://localhost:5173. Vite proxies `/api` to the backend on port 8000. Visit `/docs` for interactive OpenAPI and `/redoc` for API documentation. For backend-only use `pyweb dev`. Frontend `npm install` needs internet and has not been exercised in the packaged test environment. Run `pyweb build` to compile any npm starter. Deploy the built frontend separately using your web server and proxy `/api` to PyWeb (the alpha does not automatically serve frontend builds).

### Frontend selections

`pyweb new demo --frontend <choice>`

| Choice | Output |
|---|---|
| `html` | Jinja2 server-rendered welcome page (default) |
| `api` | Backend-first scaffold (also has a welcome page) |
| `react`, `vue`, `svelte`, `vanilla` | Actual Vite source, package manifest, development proxy, API client and example UI |
| `angular` | Built-in Angular 21 TypeScript workspace, native CLI, API proxy and auth demo (4200) |
| `next` | Built-in Next.js 16 TypeScript App Router, API proxy and auth demo (3000) |
| `nuxt` | Built-in Nuxt 4 TypeScript starter, API proxy and auth demo (3000) |
| `spring-boot` | Java RestClient integration example, not a frontend |

`pyweb frontend react` adds a starter to an existing project. `pyweb frontend angular --install` writes the built-in starter and runs npm install. No external scaffold generator is invoked. Use `pyweb frontend:list` to list choices. See docs/INTEGRATIONS.md for other clients. Official starter kits and documented frontend integrations are web-only. The common REST API remains language-independent.

### Angular, Next.js and Nuxt

```bash
pyweb new angular-app --frontend angular --install-frontend
cd angular-app
pyweb migrate
pyweb dev --with-frontend
```

Choose `--frontend next` or `--frontend nuxt` for the other kits. Without `--install-frontend`, source generation works offline; install npm dependencies later in `frontend/`. `pyweb build` runs the native framework build. Inside `frontend/`, Angular supports `npm run ng -- generate component features/example`; Next and Nuxt support `npm run dev` and `npm run build`. The three kits include a health check, registration, login, current-user dashboard and logout. Bearer tokens live only in component memory; refresh clears the local session but does not revoke the server token. Logout revokes it. Production session handling and security review are pending. Set `PYWEB_API_URL` for standalone npm commands (default http://127.0.0.1:8000); configure at build time for production. Angular static assets require a reverse proxy; Next and Nuxt require their respective server runtime for configured API proxies.

## Artisan-inspired CLI

```
pyweb new NAME --frontend react
pyweb list
pyweb about
pyweb make:controller ProductController
pyweb make:model Product
pyweb make:migration create_products
pyweb make:request ProductRequest
pyweb make:middleware AuthMiddleware
pyweb make:provider AppProvider
pyweb make:service PaymentService
pyweb make:policy ProductPolicy
pyweb make:job SendReceipt
pyweb make:event OrderPlaced
pyweb make:listener SendNotification
pyweb make:notification OrderNotification
pyweb make:factory ProductFactory
pyweb make:seeder ProductSeeder
pyweb make:test Product
pyweb migrate
pyweb migrate:status
pyweb migrate:rollback
pyweb db:seed
pyweb route:list
pyweb queue:dispatch example --payload '{"message":"Hello"}'
pyweb queue:once
pyweb queue:work
pyweb schedule:run
pyweb schedule:work
pyweb test
pyweb dev
pyweb serve --host 0.0.0.0
pyweb build
```

Generators create editable skeletons, not business logic. Migration and test skeletons intentionally fail until filled in, rather than pretending to implement work. Queue handler registration is explicit in `app/jobs/__init__.py`. Seeder entry point is `database/seeders.py`. Scheduler entry point is `app/schedule.py`; use schedule:work for recurring in-process jobs. Rollback reverts the most recently applied migration; the initial rollback drops auth and queue tables. Back up data first.

## Database and authentication

SQLite is the default. For PostgreSQL install `uv pip install -e '.[postgres]'` in the framework directory and set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/DB`. For MySQL use `.[mysql]` and `mysql+pymysql://...`. These adapters use SQLAlchemy but only SQLite was integration-tested. Run `pyweb migrate` before using auth or queues.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
 -H 'Content-Type: application/json' \
 -d '{"email":"demo@example.org","password":"local-demo-password-123"}'
```

Use the returned access token as `Authorization: Bearer TOKEN` on `/api/auth/me` and POST `/api/auth/logout`. Tokens expire after 24 hours. Passwords use Argon2; token digests rather than raw tokens are stored. Do not expose this alpha to the public without HTTPS, proper distributed rate limits, auditing, account recovery and a security review. The demo WebSocket echo endpoint is public and should be removed or authenticated before deployment.

## Documentation

- [Architecture and module inventory](docs/ARCHITECTURE.md)
- [Frontend and service integrations](docs/INTEGRATIONS.md)
- [Laravel parity roadmap and limitations](docs/PARITY.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)

See LICENSE. No package, repository, or official Laravel integration has been published as part of this archive.

## Authentication milestone (0.3.0a2)

See [authentication setup and upgrade guide](docs/AUTH-0.3.0a2.md) and [remaining milestones](docs/NEXT-MILESTONES.md). MFA enrollment/recovery and opt-in Google/GitHub OAuth client APIs are implemented; real provider tests and UI are pending.

## 0.4.0a2 update

See [release notes and upgrade guide](docs/RELEASE-0.4.0a2.md), [preliminary threat model](docs/THREAT-MODEL.md), and [test results](TEST-RESULTS.md). New: experimental OAuth delegation, opt-in passkey API, shared database rate limiting, all seven npm auth demos, `pyweb release:check`, external service/browser/security workflows and manual trusted-publisher release preparation. This is still an alpha and not published to PyPI. Install the supplied wheel locally; generated project Dockerfiles and CI must use that wheel until a reviewed package is published.
