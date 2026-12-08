# Offline retrieval relevance evaluation

Evaluate an existing vector retrieval adapter with labeled relevant IDs. Reports macro precision, recall and reciprocal rank at k. Duplicate hits do not increase relevance counts. This evaluates retrieval, not generated answer quality.

Run `pytest tests/test_ai_retrieval_evaluation.py`.
