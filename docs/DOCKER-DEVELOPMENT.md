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

Frontend npm tools run separately on the host; configure their API target to the selected loopback port. This is not complete Laravel Sail feature parity: no bundled Node frontend runner, Mailpit, search engine, browser testing service or production deployment configuration. Redis and database images are tagged, not digest-pinned. Network access to registries and dependency repositories is required for builds.

Seven local tests verify generated configurations and wrapper behavior with mocked Docker execution. The real container workflow uses a freshly built wheel for each database configuration, applies migrations, registers an account over HTTP, checks Redis and cleans up only disposable CI volumes. Docker was not installed in the local testing environment, so real container verification remains pending until CI succeeds.
