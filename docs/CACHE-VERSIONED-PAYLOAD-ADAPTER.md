# Versioned cache payload compatibility

Use dedicated cache keys for versioned application payloads across rolling upgrades. Incompatible schemas are treated as misses; concurrent writers with different versions can cause cache churn. This adapter does not migrate persistent data.

Run `pytest tests/test_cache_versioned_payload_adapter.py`.
