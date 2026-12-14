# MSS PyWeb Sail

Local Docker Compose development environment and worker overlays.

Build with `python -m build packages/sail` and install the resulting wheel alongside the matching core wheel. Import `install`, `run`, `overlay`, `write` from `mss_pyweb_sail`.

Use install with a trusted project root and a matching locally built core wheel. Docker and Compose must be installed separately. Select the required database and optional frontend/mail services. Generate worker and scheduler overlays explicitly; development configuration is not production deployment.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
