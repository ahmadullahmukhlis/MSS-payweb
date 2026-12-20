# Add aggregate token and per-model usage ceilings

- Enforce inclusive global cap
- Reject aggregate overage
- Enforce inclusive model cap
- Reject per-model overage
- Keep model budgets independent
- Allow zero-token records
- Reject boolean ceiling
- Reject negative ceiling
- Bound ceiling magnitude
- Reject fractional ceiling

Run `python -m pytest tests/test_b66_ai_usage_model_aggregation.py -q`. New limits are optional. Review compatibility before deployment.
