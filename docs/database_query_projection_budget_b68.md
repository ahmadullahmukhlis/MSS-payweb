# Preserve query limits and bound projected column inventory

- Preserve zero limit
- Preserve smaller query limit
- Enforce output row budget
- Preserve query offsets
- Support generator columns
- Reject scalar selectors
- Reject nonstring columns
- Reject duplicates
- Cap projection width
- Validate column budget type

Run `python -m pytest tests/test_b68_database_query_projection_budget.py -q`. Acceptance tests added; execution pending CI.