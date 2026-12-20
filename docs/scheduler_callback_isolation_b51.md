# Isolate scheduler failure observers and validate callback inventories

Existing API enhancement.

## Regression contracts
1. success
2. failure
3. continues
4. observer
5. legacy
6. isolated
7. empty
8. invalid name
9. invalid observer
10. invalid flag

Run `pytest tests/test_scheduler_callback_isolation.py tests/test_scheduler_callback_isolation_b51.py`.
