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
