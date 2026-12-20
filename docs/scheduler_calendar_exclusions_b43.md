# Strengthen timezone calendar exclusions with explicit inclusion dates and bounded configuration

Existing module enhancement. Review new validation boundaries when upgrading.

```python
CalendarGuard(task,weekdays=range(5),excluded=holidays,included=exceptions)
```

## Regression contracts
1. default
2. weekday
3. blocked weekday
4. included override
5. exclusion priority
6. timezone date
7. naive
8. invalid date
9. invalid weekday
10. bounded dates

Run `python -m pytest tests/test_scheduler_calendar_exclusions.py tests/test_scheduler_calendar_exclusions_b43.py`.
