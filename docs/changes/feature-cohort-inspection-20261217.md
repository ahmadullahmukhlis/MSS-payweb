# Add feature cohort evaluation and rollout change diagnostics

Ten operations:
- `with_namespace`
- `bucket_percent`
- `cohort`
- `excluded_cohort`
- `assignment_override`
- `decision`
- `evaluate_many`
- `cohort_change`
- `cohort_summary`
- `bucket_histogram`

Run `python -m pytest -q tests/test_feature_cohort_inspection_20261217.py`. CI pending.
Cohort previews ignore overrides; decision and evaluate_many honor them. Batch evaluation is not a transactional snapshot.
