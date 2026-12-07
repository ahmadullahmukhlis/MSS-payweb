# Local Docker development (Sail-inspired)

This opt-in stack is intended for local development, not production. Install Docker Engine and Compose v2 (including support for up --wait). Build a wheel from the trusted MSS PyWeb source checkout: python -m pip install build && python -m build --wheel. Install that framework source or wheel in the host CLI environment. A PyPI release is not required.

    pyweb new demo --frontend html
    cd demo
    pyweb docker:init --wheel /absolute/path/to/mss_pyweb-0.4.0a3-py3-none-any.whl --database postgres --port 8000
    pyweb docker:up
    pyweb docker:migrate
    pyweb docker:status

Open http://127.0.0.1:8000/docs. Choose postgres (17), mysql (8.4) or sqlite at initialization. Redis 7 is included and available at REDIS_URL inside the app container; the generated app's default cache remains database-backed unless explicitly configured to use Redis. The app port binds only to host loopback. Redis and the database have no published host ports. The application source is bind-mounted with the initializing user's UID/GID; Linux is the intended environment. Docker Desktop and rootless Docker require their own permissions verification. Do not run initialization with sudo just to fix permissions.

Generated files: compose.pyweb.yaml (JSON syntax, valid YAML), pyweb-docker/Dockerfile, a copied trusted framework wheel, restricted dev.env and ignore files. The build context excludes the application's source and credentials. Database credentials are randomly generated, not embedded in the Compose document. The project .env remains unchanged and is read at runtime from the mounted application. Do not share or commit dev.env, .env, or wheel files. The init command refuses existing development files; select a database deliberately before first startup. It does not perform database conversion or destructive reinstall. If you replace the wheel, remove the old wheel from the dedicated context before rebuilding, using a trusted package only.

Commands: docker:up (build, start and wait for health), docker:migrate (explicit schema migration), docker:status, docker:logs (last 100 app lines), docker:test (pytest inside the running container), docker:exec -- bash (interactive application shell, if available) and docker:down (stop/remove containers while keeping named volumes). Application tests can modify databases; use a disposable separate project/database for tests. No default destructive volume-delete command is exposed. Do not use Docker Compose down --volumes on a project with data you need.

Frontend npm tools may run separately on the host or use the optional container runner described below. This is not complete Laravel Sail feature parity: additional search engines, dedicated browser testing services, custom service presets and production deployment configuration remain outstanding. Redis and database images are tagged, not digest-pinned. Network access to registries and dependency repositories is required for builds.

Seven local tests verify generated configurations and wrapper behavior with mocked Docker execution. The real container workflow uses a freshly built wheel for each database configuration, applies migrations, registers an account over HTTP, checks Redis and cleans up only disposable CI volumes. Docker was not installed in the local testing environment, so real container verification remains pending until CI succeeds.


## Optional frontend and email services

For a newly generated npm starter, initialize with --frontend and optionally --mailpit:

    pyweb docker:init --wheel /path/to/mss_pyweb-0.4.0a3-py3-none-any.whl --database postgres --frontend --frontend-port 5173 --mailpit --mail-port 8025

The frontend service uses Node 22, binds only to host loopback and proxies /api to the application container. It detects Vite (React, Vue, Svelte, vanilla), Angular CLI, Next or Nuxt from the trusted package manifest. It runs npm ci for a lockfile or npm install otherwise, as the initializing UID/GID, then starts the corresponding dev server. This intentionally executes the trusted project's npm dependencies and may update local node_modules or generate a lockfile in the mounted frontend directory. Use a fresh trusted project, commit an appropriate lockfile and do not share the host node_modules with a different OS. The container health check tests the proxied backend. Existing generated Compose files are not overwritten; this is an initialization option, not an in-place service migration. Use a fresh development project or manually review equivalent Compose edits for an existing stack. Ports must be distinct.

Mailpit is optional and exposes its web UI at http://127.0.0.1:8025 (or the configured mail port); SMTP remains private inside the Compose network. The app receives MAIL_HOST=mailpit, MAIL_PORT=1025 and MAIL_STARTTLS=false. Use the existing Mailer explicitly:

    import os
    from pyweb.services import Mailer
    mailer = Mailer(os.environ['MAIL_HOST'], port=int(os.environ['MAIL_PORT']), starttls=False)

This SMTP configuration is strictly for disposable local test messages. Do not use actual personal data or credentials in captured email. No outbound email relay is configured. The framework's default mailer is not replaced automatically. See https://mailpit.axllent.org/docs/install/docker/ .

Six focused add-on generator tests passed locally; the additional integration test and seven-kit real Docker workflow still require CI. That workflow verifies the generated frontend root, proxied health and capture of a test message through the existing Python Mailer. No real Docker or Mailpit execution was possible in the local environment.
