# Allowlisted frontend translation catalog endpoint

Mount a router with explicitly public flat translation catalogs. Catalogs are snapshotted at registration and cached briefly; do not include user data or server-only messages.

Run `pytest tests/test_frontend_locale_catalog_endpoint.py`.
