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


def previous_nth_weekday(before,weekday,n,*,inclusive=False):
    if type(before) is not date or type(inclusive) is not bool: raise ValueError('Invalid recurrence search')
    nth_weekday(before.year,before.month,weekday,n)
    for offset in range(24):
        year,month=divmod(before.year*12+before.month-1-offset,12)
        if year<1: return None
        candidate=nth_weekday(year,month+1,weekday,n)
        if candidate and (candidate<before or inclusive and candidate==before): return candidate
    return None


def monthly_weekdays(year,month,weekday):
    return tuple(d for n in range(1,6) if (d:=nth_weekday(year,month,weekday,n)) is not None)


def matches_nth_weekday(day,weekday,n):
    if type(day) is not date: raise ValueError('Expected date')
    return nth_weekday(day.year,day.month,weekday,n)==day


def yearly_recurrences(year,weekday,n):
    return tuple(d for month in range(1,13) if (d:=nth_weekday(year,month,weekday,n)) is not None)


def recurrences_between(start,end,weekday,n,*,limit=1000):
    if type(start) is not date or type(end) is not date or start>end or type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid range')
    result=[]
    day=next_nth_weekday(start,weekday,n,inclusive=True)
    while day is not None and day<=end and len(result)<limit:
        result.append(day)
        day=next_nth_weekday(day,weekday,n)
    return tuple(result)


def next_recurrences(after,weekday,n,*,count=12):
    if type(count) is not int or not 1<=count<=1000: raise ValueError('Invalid count')
    result=[]
    for _ in range(count):
        after=next_nth_weekday(after,weekday,n)
        if after is None: break
        result.append(after)
    return tuple(result)


def recurrence_union(start,end,rules,*,limit=1000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid limit')
    rules=tuple(islice(rules,101))
    if not 1<=len(rules)<=100: raise ValueError('Invalid rule count')
    return tuple(sorted({d for weekday,n in rules for d in recurrences_between(start,end,weekday,n,limit=limit)})[:limit])


def recurrence_position(day):
    if type(day) is not date: raise ValueError('Expected date')
    return (day.day-1)//7+1


def is_last_weekday(day):
    if type(day) is not date: raise ValueError('Expected date')
    return day.day+7>calendar.monthrange(day.year,day.month)[1]


def recurrence_neighbors(day,weekday,n):
    return {'previous':previous_nth_weekday(day,weekday,n),'matches':matches_nth_weekday(day,weekday,n),'next':next_nth_weekday(day,weekday,n)}

def first_weekday(year,month,weekday):
    return nth_weekday(year,month,weekday,1)

def last_weekday(year,month,weekday):
    return nth_weekday(year,month,weekday,-1)

def weekday_occurrence_count(year,month,weekday):
    return len(monthly_weekdays(year,month,weekday))

def previous_recurrences(before,weekday,n,*,count=12):
    if type(count) is not int or not 1<=count<=1000: raise ValueError('Invalid count')
    result=[]
    for _ in range(count):
        before=previous_nth_weekday(before,weekday,n)
        if before is None: break
        result.append(before)
    return tuple(result)

def recurrence_count(start,end,weekday,n,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<10000: raise ValueError('Invalid limit')
    rows=recurrences_between(start,end,weekday,n,limit=maximum+1)
    if len(rows)>maximum: raise ValueError('Recurrence count exceeds limit')
    return len(rows)

def recurrence_days_until(day,weekday,n,*,inclusive=False):
    candidate=next_nth_weekday(day,weekday,n,inclusive=inclusive)
    return (candidate-day).days if candidate is not None else None

def recurrence_days_since(day,weekday,n,*,inclusive=False):
    candidate=previous_nth_weekday(day,weekday,n,inclusive=inclusive)
    return (day-candidate).days if candidate is not None else None

def recurrence_months(year,weekday,n):
    return tuple(d.month for d in yearly_recurrences(year,weekday,n))

def recurrence_intersection(start,end,rules,*,maximum=1000):
    if not isinstance(rules,(list,tuple)) or not 1<=len(rules)<=100 or type(maximum) is not int or not 1<=maximum<10000: raise ValueError('Invalid recurrence policy')
    sets=[]
    for weekday,n in rules:
        rows=recurrences_between(start,end,weekday,n,limit=maximum+1)
        if len(rows)>maximum: raise ValueError('Recurrence limit exceeded')
        sets.append(set(rows))
    return tuple(sorted(set.intersection(*sets)))

def recurrence_excluding(start,end,weekday,n,excluded,*,maximum=1000):
    if not isinstance(excluded,(tuple,list,set,frozenset)) or len(excluded)>1000 or any(type(d) is not date for d in excluded) or type(maximum) is not int or not 1<=maximum<10000: raise ValueError('Invalid exclusion policy')
    rows=recurrences_between(start,end,weekday,n,limit=maximum+1)
    if len(rows)>maximum: raise ValueError('Recurrence limit exceeded')
    return tuple(d for d in rows if d not in excluded)
