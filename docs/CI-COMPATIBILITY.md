# CI compatibility follow-up

The PR #12 Python 3.13 workflow reported a failure in the route:list subprocess, with 111 passed and one skipped. The subprocess stderr was not visible. The previous inventory assumed every route object exposes path; newer FastAPI router inclusion can defer route materialization. The replacement uses public OpenAPI paths plus directly exposed routes. HTTP operations excluded from OpenAPI and nested WebSockets may not appear when their router is deferred; comprehensive internal route inspection is future work.

The dependency audit reported cryptography 47.0.0 with fixes through 50.0.0. Require cryptography >=50,<51, subject to CI resolving compatible WebAuthn and other dependencies. Do not disable the audit. The framework matrix now installs the S3 extra and does not cancel other Python versions on first failure. Full verification is required on GitHub Actions.
