# Bounded transactional bulk insert service

Insert bounded batches of validated ORM records in a caller-owned transaction. Field validation occurs before adding records. Database constraints remain authoritative; roll back on flush failure. This is not a native database bulk loader.

Run `pytest tests/test_database_transactional_chunk_insert.py`.
