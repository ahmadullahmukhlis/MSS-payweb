# Bounded document chunk ingestion for persistent RAG

Chunk and embed an authorized document before replacing its deterministic chunk records in a transaction. Provider failures leave old records intact. Concurrent updates to the same document require external serialization; chunk sizes are character-based, not token-based.

Run `pytest tests/test_ai_retrieval_document_chunk_ingestion.py`.
