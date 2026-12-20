# cache-generation-tracker

Process-local namespace generation tracking for versioned cache keys. Generations reset on restart; use a persistent backend when distributed consistency is required.

Import from `pyweb.cache_generation_tracker`. Run `python -m pytest tests/test_cache_generation_tracker_1536.py`.
