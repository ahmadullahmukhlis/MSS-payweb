from datetime import date,timedelta

def _day(value):
    if type(value) is not date:
        raise ValueError("Expected date")
    return value

def is_weekday(value):
    return _day(value).weekday()<5

def next_weekday(value):
    value=_day(value)+timedelta(days=1)
    while not is_weekday(value):
        value+=timedelta(days=1)
    return value

def previous_weekday(value):
    value=_day(value)-timedelta(days=1)
    while not is_weekday(value):
        value-=timedelta(days=1)
    return value

def weekday_count(start,end):
    start,end=_day(start),_day(end)
    if end<start:
        raise ValueError("Invalid date range")
    weeks,days=divmod((end-start).days,7)
    return weeks*5+sum((start.weekday()+i)%7<5 for i in range(days))

def advance_weekdays(value,count):
    value=_day(value)
    if type(count) is not int or not 0<=count<=10000:
        raise ValueError("Invalid count")
    for _ in range(count):
        value=next_weekday(value)
    return value
