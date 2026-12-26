"""ISO week utilities using the standard library calendar."""
from datetime import date,timedelta

def _day(day):
    if type(day) is not date: raise ValueError("Expected date")
    return day

def week_identity(day):
    year,week,_=_day(day).isocalendar()
    return year,week

def week_start(day):
    return _day(day)-timedelta(days=day.weekday())

def week_end(day):
    return week_start(day)+timedelta(days=6)

def week_date(year,week,weekday=1):
    if any(type(v) is not int for v in (year,week,weekday)): raise ValueError("Invalid week coordinates")
    return date.fromisocalendar(year,week,weekday)

def weeks_in_year(year):
    if type(year) is not int: raise ValueError("Invalid year")
    return date(year,12,28).isocalendar().week

def week_label(day):
    year,week=week_identity(day)
    return f"{year:04d}-W{week:02d}"

def shift_week(day,count):
    if type(count) is not int or abs(count)>522000: raise ValueError("Invalid week shift")
    return week_start(day)+timedelta(weeks=count)

def week_distance(left,right):
    return (week_start(right)-week_start(left)).days//7

def week_dates(day):
    start=week_start(day)
    return tuple(start+timedelta(days=i) for i in range(7))

def week_range(start,end,*,limit=10000):
    if type(limit) is not int or not 0<=limit<=10000: raise ValueError("Invalid limit")
    if _day(end)<_day(start): raise ValueError("Reversed dates")
    count=week_distance(start,end)+1
    if count>limit: raise ValueError("Week budget exceeded")
    return tuple(shift_week(start,i) for i in range(count))
