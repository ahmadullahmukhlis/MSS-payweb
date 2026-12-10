# Document-authorized retrieval filter

Wrap an existing trusted vector index before supplying it to RAG. Only explicitly authorized document IDs are returned to the caller or model. The underlying index still reads candidate records; use collection isolation for stronger tenant boundaries. Bounded candidate filtering may return fewer results than requested.

Run `pytest tests/test_ai_vector_search_authorization_filter.py`.
