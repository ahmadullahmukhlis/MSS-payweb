# Atomic streaming NDJSON export

Export already-authorized records as newline-delimited JSON using atomic local storage writes. Bounds apply to total output and record count. Each record is serialized in memory; constrain individual source records separately.

Run `pytest tests/test_storage_atomic_ndjson_export.py`.
