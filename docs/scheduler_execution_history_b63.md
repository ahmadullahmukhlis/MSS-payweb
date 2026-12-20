# Add execution history state filters, aggregates and confirmed terminal retention

Retention uses an exclusive finish-time boundary, leaves running rows untouched and requires explicit confirmation. History persistence failures still propagate.

Ten regression cases.

Run `pytest tests/test_scheduler_execution_history.py tests/test_scheduler_execution_history_b63.py`.
