# Add monthly date planning

Module: `pyweb.scheduler_month_day_policy`.

- `previous_monthly_date(before,day,*,missing='skip',inclusive=False)`
- `monthly_dates_between(start,end,day,*,missing='skip',maximum=1000)`
- `monthly_date_matches(value,day,*,missing='skip')`
- `monthly_date_sequence(start,day,*,count=12,missing='skip')`
- `yearly_monthly_dates(year,day,*,missing='skip')`
- `monthly_date_neighbors(value,day,*,missing='skip')`
- `monthly_date_union(start,end,days,*,missing='skip',maximum=1000)`
- `monthly_date_delay(value,day,*,missing='skip')`
- `monthly_date_report(year,day,*,missing='skip')`
- `monthly_date_rule(day,*,missing='skip')`

Regression tests provide usage examples. CI execution pending.
