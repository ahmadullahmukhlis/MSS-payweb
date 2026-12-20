# Add bounded weighted reciprocal rank fusion

- Weight source priority
- Disable zero-weight source
- Support weight iterators
- Calculate weighted scores
- Reject mismatched weights
- Reject all-zero weights
- Reject negative weights
- Cap weight magnitude
- Reject boolean weights
- Reject string weights

Run `python -m pytest tests/test_b66_ai_retrieval_rank_fusion.py -q`. Review stricter input contracts before deployment.
