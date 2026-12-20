# Add bounded stream consumption and cooperative cancellation

Cancellation is cooperative, not a database-driver interrupt.

Ten regression cases.

Run `pytest tests/test_orm_query_streaming.py tests/test_orm_query_streaming_b58.py`.
