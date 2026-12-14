# Authorized document chunk removal

Remove deterministic document chunks from an authorized collection. Coordinate concurrent ingestion and deletion of the same document using application-level serialization. This matches the SHA-256 document prefix convention used by chunk ingestion.

Run `pytest tests/test_ai_vector_document_removal_service.py`.
