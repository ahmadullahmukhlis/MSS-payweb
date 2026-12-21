# Add scheduler monthly recurrence

API module: `pyweb.scheduler_nth_weekday`.

- `previous_nth_weekday(before,weekday,n,*,inclusive=False)`
- `monthly_weekdays(year,month,weekday)`
- `matches_nth_weekday(day,weekday,n)`
- `yearly_recurrences(year,weekday,n)`
- `recurrences_between(start,end,weekday,n,*,limit=1000)`
- `next_recurrences(after,weekday,n,*,count=12)`
- `recurrence_union(start,end,rules,*,limit=1000)`
- `recurrence_position(day)`
- `is_last_weekday(day)`
- `recurrence_neighbors(day,weekday,n)`

See regression tests for usage. CI execution pending.
