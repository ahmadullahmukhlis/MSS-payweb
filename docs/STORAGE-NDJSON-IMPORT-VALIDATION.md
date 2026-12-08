# Bounded streaming NDJSON import

Read application-authorized NDJSON files with row, line and total byte limits. Invalid input raises during iteration, so persist imported records inside a transaction to avoid partial imports.

Run `pytest tests/test_storage_ndjson_import_validation.py`.
