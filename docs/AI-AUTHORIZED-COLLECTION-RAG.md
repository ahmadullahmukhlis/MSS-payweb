# Principal-scoped retrieval augmented generation

Provide a trusted collection-level access policy before constructing persistent RAG services. Collection identifiers must come from a consistent tenant registry. This is collection isolation, not individual document authorization or protection against prompt injection.

Run `pytest tests/test_ai_authorized_collection_rag.py`.
