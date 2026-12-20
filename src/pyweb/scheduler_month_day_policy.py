import calendar
from datetime import date

def monthly_date(year, month, day, *, missing="skip"):
    if type(day) is not int or not 1<=day<=31 or missing not in ("skip","last"): raise ValueError("Invalid monthly policy")
    last=calendar.monthrange(year,month)[1]
    if day>last and missing=="skip": return None
    return date(year,month,min(day,last))
