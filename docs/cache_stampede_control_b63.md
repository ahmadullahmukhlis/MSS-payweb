# Bound cache regeneration attempts and inject deterministic wait controls

Lease expiry can allow overlapping loaders; use idempotent loaders and a lease longer than execution time. A stalled clock is bounded by the attempt cap.

Ten regression cases.

Run `pytest tests/test_cache_stampede_control.py tests/test_cache_stampede_control_b63.py`.
