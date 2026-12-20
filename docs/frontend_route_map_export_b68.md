# Add bounded frontend route exports and method filtering

- Filter methods
- Represent unmatched method sets
- Preserve default method export
- Support generator names
- Preserve route parameters
- Reject scalar route names
- Reject duplicate names
- Limit route inventory
- Reject scalar method filters
- Validate HTTP methods

Run `python -m pytest tests/test_b68_frontend_route_map_export.py -q`. Acceptance tests added; execution pending CI.