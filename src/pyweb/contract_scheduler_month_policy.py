from datetime import date
from calendar import monthrange

def month_start(value):
    if type(value) is not date:
        raise ValueError("Expected date")
    return value.replace(day=1)

def month_end(value):
    first=month_start(value)
    return first.replace(day=monthrange(first.year,first.month)[1])

def month_days(value):
    return month_end(value).day

def month_elapsed(value):
    month_start(value)
    return value.day-1

def month_remaining(value):
    return month_days(value)-value.day
