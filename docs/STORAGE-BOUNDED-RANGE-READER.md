# Bounded storage byte range streaming

Stream inclusive byte ranges from seekable local storage. Authorize objects before opening and use immutable files for consistent reads. This is not a complete HTTP Range parser.

Run `pytest tests/test_storage_bounded_range_reader.py`.
