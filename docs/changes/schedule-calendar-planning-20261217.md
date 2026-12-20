# Add timezone-aware calendar guard planning and inspection

Ten implemented behaviors:

- Resolve local date across timezone boundary
- Evaluate calendar date directly
- Explain calendar exclusion
- Find next permitted date
- Find previous permitted date
- List permitted dates in bounded interval
- List explicit exclusions within range
- Derive guard with extra exclusions
- Derive guard with replacement workweek
- Describe effective calendar settings

Run `python -m pytest -q tests/test_schedule_calendar_planning_20261217.py`.
