# orm-query-chunk-stream

Stream SQLAlchemy query results in bounded partitions, optionally yielding scalar values. Early termination closes the result. Use deterministic ordering where needed; actual server-side streaming depends on the driver and query options.

Import from `pyweb.orm_query_chunk_stream`. Run `python -m pytest tests/test_orm_query_chunk_stream_1558.py`.
