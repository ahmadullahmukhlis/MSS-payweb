# Stale-while-revalidate cache envelope

Use a dedicated cache namespace for envelopes. Stale reads are explicit; arrange refresh through an existing scheduler or queue, with a lease if required. Never serve stale authorization or payment decisions. No background task is started by this class.

Run `pytest tests/test_cache_stale_refresh_policy.py`.
