# Add bounded provider chunking for deduplicated embeddings

- Chunk unique provider calls
- Preserve default batching
- Skip empty requests
- Isolate duplicate result vectors
- Detect short provider responses
- Validate later chunks
- Reject zero batch size
- Reject boolean batch size
- Cap provider batch size
- Reject fractional batch size

Run `python -m pytest tests/test_b67_ai_embedding_deduplicated_batch.py -q`. Acceptance tests added; execution pending CI.