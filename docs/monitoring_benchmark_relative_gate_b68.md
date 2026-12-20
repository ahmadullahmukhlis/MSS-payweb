# Evaluate named benchmark suites against per-case regression budgets

- Evaluate passing suites
- Identify failing cases
- Apply per-case ratios
- Apply noise allowances
- Return deterministic case order
- Report suite size
- Reject mismatched case inventories
- Reject unknown policy names
- Reject unsupported policy options
- Enforce suite inventory budget

Run `python -m pytest tests/test_b68_monitoring_benchmark_relative_gate.py -q`. Acceptance tests added; execution pending CI.