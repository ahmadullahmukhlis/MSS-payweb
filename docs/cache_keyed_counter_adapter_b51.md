# Add bounded leased counter increments with overflow protection

Existing API enhancement. All writers must share a lease service; lease expiry can allow overlapping work.

## Regression contracts
1. increment
2. decrement
3. isolation
4. upper
5. lower
6. release
7. busy
8. invalid amount
9. invalid stored
10. invalid bounds

Run `pytest tests/test_cache_keyed_counter_adapter.py tests/test_cache_keyed_counter_adapter_b51.py`.
