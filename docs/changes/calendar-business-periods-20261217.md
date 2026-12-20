# Add business-calendar navigation and fiscal periods

Ten implemented behaviors:

- Check workweek and holidays
- Find next working day
- Find previous working day
- Shift by signed working-day count
- Count business days inclusive
- Calculate fiscal year start
- Calculate fiscal year end
- Determine fiscal quarter
- Calculate fiscal quarter boundaries
- Split date range by month

Run `python -m pytest -q tests/test_calendar_business_periods_20261217.py`.
