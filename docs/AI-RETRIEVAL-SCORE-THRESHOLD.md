# Minimum relevance vector search adapter

Wrap a cosine-similarity index before passing it into RAG. Thresholds must be calibrated per embedding model and corpus; a high score does not establish truth or authorization.

Run `pytest tests/test_ai_retrieval_score_threshold.py`.
