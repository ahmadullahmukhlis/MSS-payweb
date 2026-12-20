# Add ranked retrieval quality and evaluation diagnostics

Ten operations:
- `ranked_ids`
- `precision_at_k`
- `recall_at_k`
- `hit_at_k`
- `reciprocal_rank`
- `average_precision`
- `ndcg_at_k`
- `missed_relevant`
- `ranking_report`
- `evaluate_rankings`

Run `python -m pytest -q tests/test_retrieval_ranking_metrics_20261217.py`. CI pending.
