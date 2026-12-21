from datetime import date, datetime
def parse_date(value):
    if isinstance(value,date) and not isinstance(value,datetime): return value
    if not isinstance(value,str) or len(value)!=10: raise ValueError("Expected ISO date")
    result=date.fromisoformat(value)
    if result.isoformat()!=value: raise ValueError("Expected ISO date")
    return result

def date_in_interval(value, start=None, end=None, *, inclusive=True):
    current=parse_date(value)
    first=parse_date(start) if start is not None else None
    last=parse_date(end) if end is not None else None
    if first is not None and last is not None and first>last: raise ValueError("Reversed interval")
    return (first is None or current>first or inclusive and current==first) and (last is None or current<last or inclusive and current==last)

def date_span(start,end):
    a,b=map(parse_date,(start,end))
    if a>b: raise ValueError('Reversed interval')
    return (b-a).days

def date_count(start,end):
    return date_span(start,end)+1

def date_range(start,end,*,maximum=3660):
    from datetime import timedelta
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid range budget')
    count=date_count(start,end)
    if count>maximum: raise ValueError('Date budget exceeded')
    a=parse_date(start)
    return tuple(a+timedelta(days=i) for i in range(count))

def date_clamp(value,start,end):
    v,a,b=map(parse_date,(value,start,end));date_span(a,b)
    return min(b,max(a,v))

def date_intersection(left,right):
    if not isinstance(left,(tuple,list)) or len(left)!=2 or not isinstance(right,(tuple,list)) or len(right)!=2: raise ValueError('Invalid intervals')
    a,b=map(parse_date,left);c,d=map(parse_date,right);date_span(a,b);date_span(c,d)
    start,end=max(a,c),min(b,d)
    return (start,end) if start<=end else None

def date_overlaps(left,right):
    return date_intersection(left,right) is not None

def date_shift(start,end,days):
    from datetime import timedelta
    if type(days) is not int or abs(days)>366000: raise ValueError('Invalid shift')
    a,b=map(parse_date,(start,end));date_span(a,b)
    return a+timedelta(days=days),b+timedelta(days=days)

def weekdays_in_range(start,end,weekdays=range(5),*,maximum=3660):
    from itertools import islice
    rows=tuple(islice(weekdays,8))
    if len(rows)>7 or any(type(v) is not int or not 0<=v<=6 for v in rows): raise ValueError('Invalid weekdays')
    return tuple(d for d in date_range(start,end,maximum=maximum) if d.weekday() in rows)

def date_range_report(start,end):
    a,b=map(parse_date,(start,end))
    return {'start':a.isoformat(),'end':b.isoformat(),'days':date_count(a,b)}

def require_date_interval(value,start=None,end=None,*,inclusive=True):
    if type(inclusive) is not bool or not date_in_interval(value,start,end,inclusive=inclusive): raise ValueError('Date outside interval')
    return parse_date(value)
