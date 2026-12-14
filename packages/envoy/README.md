# MSS PyWeb Envoy

Explicit SSH deployment tasks with strict host verification.

Build with `python -m build packages/envoy` and install the resulting wheel alongside the matching core wheel. Import `Host`, `Task`, `Deployment` from `mss_pyweb_envoy`.

Configure known hosts and least-privilege credentials outside the package. Define fixed trusted Host and Task configurations and use Deployment dry-run before execution. This runner stops on failure and does not provide an automatic rollback guarantee.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
