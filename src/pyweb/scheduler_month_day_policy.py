import calendar
from datetime import date

def monthly_date(year, month, day, *, missing="skip"):
    if type(day) is not int or not 1<=day<=31 or missing not in ("skip","last"): raise ValueError("Invalid monthly policy")
    last=calendar.monthrange(year,month)[1]
    if day>last and missing=="skip": return None
    return date(year,month,min(day,last))


def next_monthly_date(after,day,*,missing="skip",inclusive=False):
    if type(after) is not date or type(inclusive) is not bool:raise ValueError("Invalid monthly search")
    monthly_date(after.year,after.month,day,missing=missing)
    for offset in range(13):
        year,month=divmod(after.year*12+after.month-1+offset,12)
        if year>9999:return None
        candidate=monthly_date(year,month+1,day,missing=missing)
        if candidate is not None and (candidate>after or (inclusive and candidate==after)):return candidate
    return None


def previous_monthly_date(before,day,*,missing='skip',inclusive=False):
    if type(before) is not date or type(inclusive) is not bool: raise ValueError('Invalid search')
    monthly_date(before.year,before.month,day,missing=missing)
    for offset in range(13):
        year,month=divmod(before.year*12+before.month-1-offset,12)
        if year<1: return None
        candidate=monthly_date(year,month+1,day,missing=missing)
        if candidate is not None and (candidate<before or inclusive and candidate==before): return candidate
    return None


def monthly_dates_between(start,end,day,*,missing='skip',maximum=1000):
    if type(start) is not date or type(end) is not date or start>end or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid range')
    rows=[];current=next_monthly_date(start,day,missing=missing,inclusive=True)
    while current is not None and current<=end:
        if len(rows)>=maximum: raise ValueError('Recurrence budget exceeded')
        rows.append(current);current=next_monthly_date(current,day,missing=missing)
    return tuple(rows)


def monthly_date_matches(value,day,*,missing='skip'):
    if type(value) is not date: raise ValueError('Expected date')
    return monthly_date(value.year,value.month,day,missing=missing)==value


def monthly_date_sequence(start,day,*,count=12,missing='skip'):
    if type(count) is not int or not 1<=count<=1000: raise ValueError('Invalid count')
    rows=[];current=next_monthly_date(start,day,missing=missing,inclusive=True)
    while current is not None and len(rows)<count:
        rows.append(current);current=next_monthly_date(current,day,missing=missing)
    return tuple(rows)


def yearly_monthly_dates(year,day,*,missing='skip'):
    return tuple(v for month in range(1,13) if (v:=monthly_date(year,month,day,missing=missing)) is not None)


def monthly_date_neighbors(value,day,*,missing='skip'):
    return {'previous':previous_monthly_date(value,day,missing=missing),'current':monthly_date_matches(value,day,missing=missing),'next':next_monthly_date(value,day,missing=missing)}


def monthly_date_union(start,end,days,*,missing='skip',maximum=1000):
    from itertools import islice
    rows=tuple(islice(days,32))
    if not 1<=len(rows)<=31 or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid recurrence policy')
    result=set()
    for day in rows:
        result.update(monthly_dates_between(start,end,day,missing=missing,maximum=maximum))
        if len(result)>maximum: raise ValueError('Recurrence budget exceeded')
    return tuple(sorted(result))


def monthly_date_delay(value,day,*,missing='skip'):
    candidate=next_monthly_date(value,day,missing=missing,inclusive=True)
    return (candidate-value).days if candidate is not None else None


def monthly_date_report(year,day,*,missing='skip'):
    rows=yearly_monthly_dates(year,day,missing=missing)
    return {'dates':rows,'skipped_months':tuple(m for m in range(1,13) if m not in {v.month for v in rows}),'clamped':tuple(v for v in rows if v.day!=day)}


def monthly_date_rule(day,*,missing='skip'):
    monthly_date(2000,1,day,missing=missing)
    return lambda value:monthly_date_matches(value,day,missing=missing)

def monthly_date_count(start,end,day,**options):
    return len(monthly_dates_between(start,end,day,**options))

def monthly_date_first(start,end,day,**options):
    return next(iter(monthly_dates_between(start,end,day,**options)),None)

def monthly_date_last(start,end,day,**options):
    rows=monthly_dates_between(start,end,day,**options)
    return rows[-1] if rows else None

def monthly_date_gaps(start,end,day,**options):
    rows=monthly_dates_between(start,end,day,**options)
    return tuple((y-x).days for x,y in zip(rows,rows[1:]))

def monthly_date_intersection(start,end,left,right,**options):
    return tuple(sorted(set(monthly_dates_between(start,end,left,**options))&set(monthly_dates_between(start,end,right,**options))))

def monthly_date_exclusions(start,end,day,excluded,**options):
    if not isinstance(excluded,(list,tuple,set,frozenset)) or len(excluded)>1000 or any(type(v) is not date for v in excluded): raise ValueError('Invalid excluded dates')
    return tuple(d for d in monthly_dates_between(start,end,day,**options) if d not in excluded)

def monthly_date_quarters(year,day,*,missing='skip'):
    rows=yearly_monthly_dates(year,day,missing=missing)
    return {q:tuple(v for v in rows if (v.month-1)//3+1==q) for q in range(1,5)}

def monthly_date_require(value,day,*,missing='skip'):
    if not monthly_date_matches(value,day,missing=missing): raise ValueError('Not a scheduled date')
    return value

def monthly_date_previous_delay(value,day,*,missing='skip'):
    candidate=previous_monthly_date(value,day,missing=missing,inclusive=True)
    return (value-candidate).days if candidate is not None else None

def monthly_date_collision_report(start,end,days,*,missing='skip',maximum=1000):
    if not isinstance(days,(list,tuple)) or not 1<=len(days)<=31 or len(set(days))!=len(days): raise ValueError('Invalid days')
    result={}
    for day in days:
        for d in monthly_dates_between(start,end,day,missing=missing,maximum=maximum): result.setdefault(d,[]).append(day)
        if len(result)>maximum: raise ValueError('Recurrence budget exceeded')
    return {d:tuple(v) for d,v in sorted(result.items()) if len(v)>1}
