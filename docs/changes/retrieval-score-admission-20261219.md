# Add strict scored-hit validation and bounded retrieval diagnostics

- `validate_threshold`
- `validate_hit`
- `checked_hits`
- `filter_hits`
- `rank_hits`
- `score_report`
- `require_evidence`
- `search_checked`
- `search_authorized`
- `StrictThresholdIndex`

Test: `python -m pytest -q tests/test_retrieval_score_admission_20261219.py`. CI pending.

Post-filtering does not refill results or replace index-level tenant isolation; scores are assumed cosine similarities.
