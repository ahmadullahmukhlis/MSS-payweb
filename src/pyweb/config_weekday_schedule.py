"""Bounded weekday schedules using Python weekday numbering (Monday=0)."""
from datetime import date, timedelta

def weekdays(values):
    if not isinstance(values, (list, tuple, set, frozenset)) or len(values)>7:
        raise ValueError("Expected at most seven weekdays")
    if any(type(v) is not int or not 0<=v<=6 for v in values):
        raise ValueError("Invalid weekday")
    return frozenset(values)

def _day(value):
    if type(value) is not date:
        raise ValueError("Expected date")
    return value

def active_on(day, schedule):
    return _day(day).weekday() in weekdays(schedule)

def next_active(day, schedule, *, inclusive=False):
    day, allowed = _day(day), weekdays(schedule)
    if not allowed:
        return None
    offset = min((v-day.weekday())%7 or (0 if inclusive else 7) for v in allowed)
    return day+timedelta(days=offset)

def previous_active(day, schedule, *, inclusive=False):
    day, allowed = _day(day), weekdays(schedule)
    if not allowed:
        return None
    offset = min((day.weekday()-v)%7 or (0 if inclusive else 7) for v in allowed)
    return day-timedelta(days=offset)

def count_active(start, end, schedule):
    start, end, allowed = _day(start), _day(end), weekdays(schedule)
    days = (end-start).days
    if days<0:
        raise ValueError("Reversed range")
    weeks, rest = divmod(days,7)
    return weeks*len(allowed)+sum((start.weekday()+i)%7 in allowed for i in range(rest))

def inactive_days(schedule):
    return frozenset(range(7))-weekdays(schedule)

def union_days(left,right):
    return weekdays(left)|weekdays(right)

def intersect_days(left,right):
    return weekdays(left)&weekdays(right)

def shift_days(schedule, offset):
    if type(offset) is not int:
        raise ValueError("Invalid offset")
    return frozenset((v+offset)%7 for v in weekdays(schedule))

def active_dates(start,end,schedule,*,limit=10000):
    start,end,allowed=_day(start),_day(end),weekdays(schedule)
    if type(limit) is not int or not 0<=limit<=10000:
        raise ValueError("Invalid limit")
    if count_active(start,end,allowed)>limit:
        raise ValueError("Schedule exceeds limit")
    result=[]
    current=next_active(start,allowed,inclusive=True) if start<end else None
    while current is not None and current<end:
        result.append(current)
        if (end-current).days<=1:
            break
        distance=min((v-current.weekday())%7 or 7 for v in allowed)
        if distance >= (end-current).days:
            break
        current+=timedelta(days=distance)
    return tuple(result)
