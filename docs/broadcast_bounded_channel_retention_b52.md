# Add explicit confirmation and bounded channel retention cursors

Existing API enhancement. 

## Regression contracts
1. dry run
2. confirmed
3. channel scope
4. boundary
5. limit
6. cursor
7. empty
8. invalid confirmation
9. invalid cursor
10. invalid channel

Run `pytest tests/test_broadcast_bounded_channel_retention.py tests/test_broadcast_bounded_channel_retention_b52.py`.
