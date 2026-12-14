# MSS PyWeb Fortify

Account security, recovery and verified account dependencies.

Build with `python -m build packages/fortify` and install the resulting wheel alongside the matching core wheel. Import `fortify_router`, `verified_dependency` from `mss_pyweb_fortify`.

Mount fortify_router with an Auth instance, trusted delivery callback and configured rate limiter. Apply core account, recovery and session migrations. Configure actual mail delivery and appropriate per-account throttling before deployment.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
