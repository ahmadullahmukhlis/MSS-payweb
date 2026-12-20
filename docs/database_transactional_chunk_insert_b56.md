# Validate required row fields and bounded insert inventories before creating records

Field and row admission is completed before ORM objects are constructed. Flush errors still require the caller's normal transaction rollback.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transactional_chunk_insert.py tests/test_database_transactional_chunk_insert_b56.py`.
