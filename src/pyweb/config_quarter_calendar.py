"""Calendar and fiscal quarters with explicit fiscal start month."""
from datetime import date, timedelta
from calendar import monthrange

def _month(value):
    if type(value) is not int or not 1<=value<=12: raise ValueError("Invalid month")
    return value

def _date(value):
    if type(value) is not date: raise ValueError("Expected date")
    return value

def quarter_number(day, *, start_month=1):
    return (_date(day).month-_month(start_month))%12//3+1

def fiscal_year(day, *, start_month=1):
    return _date(day).year-int(day.month<_month(start_month))

def quarter_start(day, *, start_month=1):
    day=_date(day); start_month=_month(start_month)
    offset=(day.month-start_month)%3
    index=day.year*12+day.month-1-offset
    year,month=divmod(index,12)
    return date(year,month+1,1)

def shift_quarter(day, count, *, start_month=1):
    if type(count) is not int or not -40000<=count<=40000: raise ValueError("Invalid count")
    first=quarter_start(day,start_month=start_month)
    year,month=divmod(first.year*12+first.month-1+count*3,12)
    return date(year,month+1,1)

def quarter_end(day, *, start_month=1):
    first=quarter_start(day,start_month=start_month)
    year,month=divmod(first.year*12+first.month-1+2,12)
    return date(year,month+1,monthrange(year,month+1)[1])

def quarter_days(day, **kwargs):
    return (quarter_end(day,**kwargs)-quarter_start(day,**kwargs)).days+1

def quarter_elapsed(day, **kwargs):
    return (_date(day)-quarter_start(day,**kwargs)).days+1

def quarter_remaining(day, **kwargs):
    return (quarter_end(day,**kwargs)-_date(day)).days

def quarter_label(day, **kwargs):
    return f"FY{fiscal_year(day,**kwargs):04d}-Q{quarter_number(day,**kwargs)}"

def same_quarter(left,right,**kwargs):
    return quarter_start(left,**kwargs)==quarter_start(right,**kwargs)
