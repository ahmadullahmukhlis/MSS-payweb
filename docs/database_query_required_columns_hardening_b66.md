# Bound mapped-column projection and reject ambiguous selectors

- Reject string selectors
- Reject binary selectors
- Reject noniterable selectors
- Reject empty projections
- Reject duplicate columns
- Reject unknown columns
- Reject unhashable values
- Enforce count budget
- Reject boolean budget
- Accept bounded generators

Run `python -m pytest tests/test_b66_database_query_required_columns.py -q`. Review stricter input contracts before deployment.
