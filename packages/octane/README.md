# MSS PyWeb Octane

Bounded multi-worker production ASGI server configuration.

Build with `python -m build packages/octane` and install the resulting wheel alongside the matching core wheel. Import `ServerConfig`, `serve` from `mss_pyweb_octane`.

Configure ServerConfig explicitly and launch serve from an import-safe main guard. Defaults protect against untrusted proxy headers. A reviewed TLS reverse proxy, deployment configuration, application lifecycle testing and load testing are still required.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
