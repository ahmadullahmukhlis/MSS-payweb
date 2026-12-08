# Bounded local storage inventory pages

Expose bounded inventory responses for trusted local disk directories. Storage.files still enumerates the entire directory, so this is response pagination rather than bounded filesystem traversal. Concurrent changes can affect pages.

Run `pytest tests/test_storage_directory_manifest_pagination.py`.
