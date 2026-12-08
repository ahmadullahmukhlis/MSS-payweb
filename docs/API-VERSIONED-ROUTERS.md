# Explicit API version routing and retirement metadata

Register separate FastAPI routers through VersionedAPI for explicit /api/vN endpoints. The optional sunset_header helper returns retirement metadata for response middleware to apply; it does not automatically modify responses or disable retired versions.

Run `pytest tests/test_api_versioned_routers.py`.
