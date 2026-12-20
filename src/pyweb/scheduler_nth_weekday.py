import calendar
from datetime import date

def nth_weekday(year,month,weekday,n):
    if type(weekday) is not int or not 0<=weekday<=6 or type(n) is not int or n not in (-1,1,2,3,4,5): raise ValueError("Invalid recurrence")
    matches=[day for day in range(1,calendar.monthrange(year,month)[1]+1) if date(year,month,day).weekday()==weekday]
    if n==-1: return date(year,month,matches[-1])
    return date(year,month,matches[n-1]) if n<=len(matches) else None


def next_nth_weekday(after,weekday,n,*,inclusive=False):
    if type(after) is not date or type(inclusive) is not bool:raise ValueError("Invalid recurrence search")
    nth_weekday(after.year,after.month,weekday,n)
    for offset in range(24):
        year,month=divmod(after.year*12+after.month-1+offset,12)
        if year>9999:return None
        candidate=nth_weekday(year,month+1,weekday,n)
        if candidate is not None and (candidate>after or inclusive and candidate==after):return candidate
    return None
