# Authorized collection vector record metadata pages

List bounded metadata pages without returning vectors or document contents. The policy must authorize collection access; identifiers and lengths can still be sensitive. Concurrent writes may change subsequent pages.

Run `pytest tests/test_ai_vector_record_pagination.py`.
