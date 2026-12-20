# Validate relevance labels and provider results before scoring

- Reject blank labels
- Bound relevance IDs
- Reject control characters
- Reject binary labels
- Reject null hits
- Reject missing hit IDs
- Reject non-string hit IDs
- Reject blank hit IDs
- Bound provider hit IDs
- Validate cutoff before provider work

Run `python -m pytest tests/test_b66_ai_retrieval_regression_gate.py -q`. Review stricter input contracts before deployment.
