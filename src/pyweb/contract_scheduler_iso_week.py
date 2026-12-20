from datetime import date,timedelta
def _date(value):
    if type(value) is not date:
        raise ValueError("Expected date")
    return value
def iso_week_key(value):
    year,week,_=_date(value).isocalendar()
    return year,week
def week_start(value):
    value=_date(value)
    return value-timedelta(days=value.weekday())
def week_end(value):
    return week_start(value)+timedelta(days=6)
def same_iso_week(left,right):
    return iso_week_key(left)==iso_week_key(right)
def week_dates(value):
    start=week_start(value)
    return tuple(start+timedelta(days=i) for i in range(7))
