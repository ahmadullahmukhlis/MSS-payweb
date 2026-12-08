# Strict JSON cache codec adapter

Use dedicated cache keys for JSON-serializable application data with explicit size bounds and detached reads. Existing raw cache entries are not compatible. Do not use a shared cache as a trusted authorization database.

Run `pytest tests/test_cache_json_codec_adapter.py`.
