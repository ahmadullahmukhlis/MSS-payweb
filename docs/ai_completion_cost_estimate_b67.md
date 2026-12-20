# Add exact batch completion cost reporting and spending ceilings

- Sum input cost
- Sum output cost
- Calculate total cost
- Count calls per model
- Separate model costs
- Handle empty inventory
- Honor exact spending cap
- Reject spending overage
- Bound usage inventory
- Exclude completion content

Run `python -m pytest tests/test_b67_ai_completion_cost_estimate.py -q`. Acceptance tests added; execution pending CI.