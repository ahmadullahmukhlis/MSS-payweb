# Support scoped deterministic scheduler jitter while preserving legacy slot hashes

Existing API enhancement.

## Regression contracts
1. legacy
2. repeat
3. range
4. single
5. namespace encoding
6. invalid name
7. invalid namespace
8. negative
9. boolean window
10. slot cap

Run `pytest tests/test_scheduler_deterministic_jitter.py tests/test_scheduler_deterministic_jitter_b51.py`.
