import calendar
from datetime import date

def nth_weekday(year,month,weekday,n):
    if type(weekday) is not int or not 0<=weekday<=6 or type(n) is not int or n not in (-1,1,2,3,4,5): raise ValueError("Invalid recurrence")
    matches=[day for day in range(1,calendar.monthrange(year,month)[1]+1) if date(year,month,day).weekday()==weekday]
    if n==-1: return date(year,month,matches[-1])
    return date(year,month,matches[n-1]) if n<=len(matches) else None
