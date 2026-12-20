# Add bounded atomic Redis multi-key deletion and strict cache reads

All deletion keys share the existing Redis Cluster hash slot. Mock tests verify command construction, not live Redis behavior.

Ten regression cases.

Run `pytest tests/test_cache_atomic.py tests/test_cache_atomic_b63.py`.
