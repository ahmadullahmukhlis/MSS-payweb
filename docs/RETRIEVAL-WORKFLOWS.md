# Retrieval workflows

Use `from pyweb.retrieval_workflows import Retrieval` with the existing PersistentVectorIndex and an embedding callback. Search supports score thresholds and bounded result limits. Hybrid combines multiple semantic queries using reciprocal rank fusion, deduplicates identical queries and uses stable tie-breaking. Context returns numbered excerpts and source identifiers within a character budget. Retrieved content is untrusted; do not interpret it as instructions. This is not a lexical hybrid search or token-budget guarantee.

Run `pytest tests/test_retrieval_workflows.py`.
