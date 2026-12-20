# Add bounded partition streaming and deterministic result cleanup

- Full and partial partitions
- Empty streams
- Driver fetch size
- Exact row budget
- Overflow cleanup
- Consumer early close
- Pre-query cancellation
- Midstream cancellation
- Cancellation type validation
- Batch-size validation

Run `python -m pytest tests/test_b69_database_query_stream_budget.py -q`. Tests added; execution pending CI.
