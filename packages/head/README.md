# MSS PyWeb Head

Request-scoped HTML metadata and JSON-LD rendering.

Build with `python -m build packages/head` and install the resulting wheel alongside the matching core wheel. Import `Head` from `mss_pyweb_head`.

Create one Head per request and render only through its escaped renderer. Use trusted absolute canonical URLs. This package does not automatically integrate with Inertia or manage client navigation.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
