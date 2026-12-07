# calendar-periods

Opt-in helpers in `pyweb.calendar_periods`.

- `month_start`: `month_start(D)==date(2024,2,1)`
- `month_end`: `month_end(D)==date(2024,2,29)`
- `quarter_start`: `quarter_start(D)==date(2024,1,1)`
- `quarter_end`: `quarter_end(D)==date(2024,3,31)`
- `week_start`: `week_start(D)==date(2024,2,12)`
- `week_end`: `week_end(D)==date(2024,2,18)`
- `year_start`: `year_start(D)==date(2024,1,1)`
- `year_end`: `year_end(D)==date(2024,12,31)`
- `add_months`: `add_months(date(2024,1,31),1)==date(2024,2,29)`
- `days_between`: `days_between(D,D+timedelta(days=2))==2`
- `dates_between`: `len(dates_between(D,D))==1`
- `business_days`: `business_days(date(2024,2,16),date(2024,2,19),[date(2024,2,19)])==[date(2024,2,16)]`

Run `python -m pytest -q tests/test_calendar_periods.py`. Tests not executed. Money helpers do not infer currency scales or local tax law; calendar business days use caller-provided holidays.
