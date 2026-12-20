import calendar
from datetime import date

def monthly_date(year, month, day, *, missing="skip"):
    if type(day) is not int or not 1<=day<=31 or missing not in ("skip","last"): raise ValueError("Invalid monthly policy")
    last=calendar.monthrange(year,month)[1]
    if day>last and missing=="skip": return None
    return date(year,month,min(day,last))


def next_monthly_date(after,day,*,missing="skip",inclusive=False):
    if type(after) is not date or type(inclusive) is not bool:raise ValueError("Invalid monthly search")
    monthly_date(after.year,after.month,day,missing=missing)
    for offset in range(13):
        year,month=divmod(after.year*12+after.month-1+offset,12)
        if year>9999:return None
        candidate=monthly_date(year,month+1,day,missing=missing)
        if candidate is not None and (candidate>after or (inclusive and candidate==after)):return candidate
    return None
