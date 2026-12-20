# Add locale catalog inventory and aggregate byte budgets with cache policy

- Unicode translations
- Regional locale names
- Unknown locale handling
- Configurable cache duration
- Snapshot isolation
- Locale count budget
- Aggregate byte limit
- Individual catalog byte limit
- Reject invalid locale names
- Validate cache duration

Run `python -m pytest tests/test_b69_frontend_locale_catalog_endpoint.py -q`. Tests added; execution pending CI.
