# Secret-excluding configuration snapshot cache

Save nonsecret Settings fields to a trusted deployment directory with atomic replacement. Inject database URL separately at runtime. Pass loaded Settings explicitly to Application. Rebuild snapshot after configuration changes. Protect directory integrity; this is not an encrypted secrets cache.

Run `pytest tests/test_config_safe_snapshot.py`.
