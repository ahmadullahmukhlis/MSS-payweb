# Bounded atomic storage copy

Uses Storage.put_stream atomic replacement and enforces a byte budget. Authorize both paths before invoking. Concurrent changes to source content are not prevented.

Run `pytest tests/test_storage_atomic_copy_budget.py`.
