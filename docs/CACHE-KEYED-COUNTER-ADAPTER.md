# Lease-protected cache counter updates

Use a dedicated shared cache and shared lease service. The lease must outlast the entire read/write operation. This is not a fencing-token or strongly consistent financial counter; use atomic database updates for correctness-critical accounting.

Run `pytest tests/test_cache_keyed_counter_adapter.py`.
