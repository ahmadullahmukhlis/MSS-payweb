# Validate replay timestamps and isolate webhook claim namespaces

Existing API enhancement. Use a shared lease backend and stable namespace per trusted provider; replay protection expires with the lease.

## Regression contracts
1. valid
2. inclusive
3. old
4. future
5. altered
6. bad signature
7. invalid clock
8. invalid timestamp
9. replay
10. namespace

Run `pytest tests/test_webhook_replay_window.py tests/test_webhook_replay_window_b52.py`.
