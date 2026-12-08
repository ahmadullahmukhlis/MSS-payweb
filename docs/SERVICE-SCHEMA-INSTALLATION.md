# Explicit service schema installation

Explicitly install selected service models in disposable development databases and check whether their tables exist. Production upgrades require reviewed migrations; create_all does not alter existing columns or guarantee schema compatibility.

Run `pytest tests/test_service_schema_installation.py`.
