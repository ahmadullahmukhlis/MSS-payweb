from datetime import date,datetime,time,timedelta,timezone
def _date(v):return v if type(v) is date else date.fromisoformat(v)
def _instant(v):
    d=datetime.fromisoformat(v) if isinstance(v,str) else v
    if not isinstance(d,datetime) or d.utcoffset() is None:raise ValueError("Expected aware datetime")
    return d.astimezone(timezone.utc)
def valid_date(v):
    try:_date(v);return True
    except (ValueError,TypeError):return False
def valid_instant(v):
    try:_instant(v);return True
    except (ValueError,TypeError):return False
def before_date(v,b):return _date(v)<_date(b)
def after_date(v,b):return _date(v)>_date(b)
def date_between(v,a,b):
    lower,upper=_date(a),_date(b)
    if lower>upper:raise ValueError("Invalid date interval")
    return lower<=_date(v)<=upper
def before_instant(v,b):return _instant(v)<_instant(b)
def after_instant(v,b):return _instant(v)>_instant(b)
def instant_between(v,a,b):
    lower,upper=_instant(a),_instant(b)
    if lower>upper:raise ValueError("Invalid instant interval")
    return lower<=_instant(v)<=upper
def minimum_age(birth,today,years):
    if type(years) is not int or years<0:raise ValueError("Invalid age")
    b,t=_date(birth),_date(today)
    return b<=t and t.year-b.year-((t.month,t.day)<(b.month,b.day))>=years
def weekday_allowed(v,days):return _date(v).weekday() in days
def max_span(start,end,days):
    if type(days) is not int or days<0:raise ValueError("Invalid span")
    return 0<=(_date(end)-_date(start)).days<=days
def within_seconds(v,reference,seconds):
    if type(seconds) is not int or seconds<0:raise ValueError("Invalid tolerance")
    return abs((_instant(v)-_instant(reference)).total_seconds())<=seconds

def on_or_before(value,bound):return _date(value)<=_date(bound)

def on_or_after(value,bound):return _date(value)>=_date(bound)

def date_exclusive(value,start,end):
    a,b=_date(start),_date(end)
    if a>=b:raise ValueError("Invalid interval")
    return a<_date(value)<b

def day_distance(start,end):return (_date(end)-_date(start)).days

def elapsed_seconds(start,end):
    return (_instant(end).astimezone(timezone.utc)-_instant(start).astimezone(timezone.utc)).total_seconds()

def instant_on_or_before(value,bound):return elapsed_seconds(value,bound)>=0

def instant_on_or_after(value,bound):return elapsed_seconds(bound,value)>=0

def minimum_span(start,end,days):
    if type(days) is not int or days<0:raise ValueError("Invalid span")
    return day_distance(start,end)>=days

def duration_between(start,end,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:raise ValueError("Invalid duration")
    return minimum<=elapsed_seconds(start,end)<=maximum

def maximum_age(birth,today,years):
    if type(years) is not int or years<0:raise ValueError("Invalid age")
    b,t=_date(birth),_date(today)
    return b<=t and not minimum_age(b,t,years+1)

def same_date(left,right):
    return _date(left)==_date(right)

def same_instant(left,right):
    return _instant(left)==_instant(right)

def same_month(left,right):
    a,b=_date(left),_date(right)
    return (a.year,a.month)==(b.year,b.month)

def same_iso_week(left,right):
    return _date(left).isocalendar()[:2]==_date(right).isocalendar()[:2]

def is_month_start(value):
    return _date(value).day==1

def is_month_end(value):
    from calendar import monthrange
    d=_date(value)
    return d.day==monthrange(d.year,d.month)[1]

def is_weekend(value,days=(5,6)):
    if not isinstance(days,(tuple,list)) or not days or any(type(d) is not int or not 0<=d<=6 for d in days): raise ValueError('Invalid weekend days')
    return weekday_allowed(value,days)

def date_span_between(start,end,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError('Invalid span')
    return minimum<=day_distance(start,end)<=maximum

def instant_half_open(value,start,end):
    a,b,x=_instant(start),_instant(end),_instant(value)
    if a>=b: raise ValueError('Invalid interval')
    return a<=x<b

def age_between(birth,today,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError('Invalid age range')
    return minimum_age(birth,today,minimum) and maximum_age(birth,today,maximum)


def valid_local_time(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?",value): return False
    try: time.fromisoformat(value)
    except ValueError: return False
    return True

def local_time_between(value,lower,upper,*,wrap_midnight=False):
    if type(wrap_midnight) is not bool or not all(valid_local_time(v) for v in (value,lower,upper)):
        raise ValueError("Invalid local time interval")
    x,a,b=map(time.fromisoformat,(value,lower,upper))
    if a>b:
        if not wrap_midnight: raise ValueError("Reversed local interval")
        return x>=a or x<=b
    return a<=x<=b

def date_ranges_overlap(a_start,a_end,b_start,b_end):
    a,b,c,d=map(_date,(a_start,a_end,b_start,b_end))
    if a>b or c>d: raise ValueError("Invalid date range")
    return max(a,c)<=min(b,d)

def instant_ranges_overlap(a_start,a_end,b_start,b_end):
    a,b,c,d=map(_instant,(a_start,a_end,b_start,b_end))
    if a>=b or c>=d: raise ValueError("Invalid instant range")
    return max(a,c)<min(b,d)

def date_range_contains(start,end,inner_start,inner_end):
    a,b,c,d=map(_date,(start,end,inner_start,inner_end))
    if a>b or c>d: raise ValueError("Invalid date range")
    return a<=c<=d<=b

def instant_range_contains(start,end,inner_start,inner_end):
    a,b,c,d=map(_instant,(start,end,inner_start,inner_end))
    if a>=b or c>=d: raise ValueError("Invalid instant range")
    return a<=c<d<=b

def date_not_in(value,blocked,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid date budget")
    rows=tuple(islice(blocked,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many dates")
    return _date(value) not in set(map(_date,rows))

def date_within_days(value,reference,*,past=0,future=0):
    if any(type(v) is not int or v<0 for v in (past,future)): raise ValueError("Invalid day limits")
    return -past<=day_distance(reference,value)<=future

def instant_within_window(value,reference,*,past_seconds=0,future_seconds=0):
    if any(type(v) is not int or v<0 for v in (past_seconds,future_seconds)): raise ValueError("Invalid second limits")
    return -past_seconds<=elapsed_seconds(reference,value)<=future_seconds

def dates_strictly_ordered(values,*,maximum=1000):
    from itertools import islice,pairwise
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid date budget")
    selected=tuple(islice(values,maximum+1))
    if len(selected)>maximum: raise ValueError("Too many dates")
    return all(a<b for a,b in pairwise(map(_date,selected)))
