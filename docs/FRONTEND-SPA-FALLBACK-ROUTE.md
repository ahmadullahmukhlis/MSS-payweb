# Restricted frontend SPA route fallback

Serve a trusted compiled SPA shell within a dedicated prefix. Mount specific API and asset routes first. Dot-containing paths intentionally return 404. The shell must not contain user-specific data.

Run `pytest tests/test_frontend_spa_fallback_route.py`.
