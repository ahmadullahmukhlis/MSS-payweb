# Bounded batch embedding ingestion

Use ingest with PersistentVectorIndex or a compatible put(key, vector, text) adapter and a provider-specific batch embedding callback. Validates input and each embedding batch. Earlier writes can persist if a later batch fails; use stable IDs to retry.

Run `pytest tests/test_ai_embedding_batches.py`.
