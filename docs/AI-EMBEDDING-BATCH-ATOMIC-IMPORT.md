# Transactional persistent vector batch import

Import already-generated embeddings into an authorized PersistentVectorIndex collection in one transaction. Prevalidate duplicate keys, dimensions and aggregate size. This does not enforce the collection's global capacity or obtain paid embeddings.

Run `pytest tests/test_ai_embedding_batch_atomic_import.py`.
