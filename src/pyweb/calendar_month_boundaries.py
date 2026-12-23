from datetime import date, timedelta
from calendar import monthrange

def month_start(d):
    return d.replace(day=1)


def month_end(d):
    return d.replace(day=monthrange(d.year,d.month)[1])


def month_days(d):
    return monthrange(d.year,d.month)[1]


def next_month(d):
    return month_end(d)+timedelta(days=1)


def previous_month(d):
    return month_start(month_start(d)-timedelta(days=1))


def month_dates(d):
    return [month_start(d)+timedelta(days=i) for i in range(month_days(d))]


def month_remaining(d):
    return (month_end(d)-d).days


def month_elapsed(d):
    return d.day-1


def month_weekdays(d):
    return [day for day in month_dates(d) if day.weekday()<5]


def month_weekends(d):
    return [day for day in month_dates(d) if day.weekday()>=5]

def shift_month(d,offset,*,clamp=True):
    if type(offset) is not int or type(clamp) is not bool: raise ValueError("Invalid month shift")
    index=d.year*12+d.month-1+offset; year,month=divmod(index,12); month+=1
    last=monthrange(year,month)[1]
    if d.day>last and not clamp: raise ValueError("Day absent in target month")
    return d.replace(year=year,month=month,day=min(d.day,last))

def month_distance(first,last):
    return (last.year-first.year)*12+last.month-first.month

def month_periods(first,last,*,maximum=1200):
    count=month_distance(first,last)+1
    if type(maximum) is not int or not 1<=maximum<=1200 or not 1<=count<=maximum or first>last: raise ValueError("Invalid month interval")
    return tuple(month_start(shift_month(first,i)) for i in range(count))

def month_business_dates(d,*,holidays=(),weekend=(5,6)):
    if not isinstance(weekend,(list,tuple)) or any(type(v) is not int or not 0<=v<=6 for v in weekend): raise ValueError("Invalid weekend")
    blocked=set(holidays)
    return tuple(day for day in month_dates(d) if day.weekday() not in weekend and day not in blocked)

def month_first_business_day(d,**policy):
    days=month_business_dates(d,**policy)
    return days[0] if days else None

def month_last_business_day(d,**policy):
    days=month_business_dates(d,**policy)
    return days[-1] if days else None

def month_nth_business_day(d,n,**policy):
    days=month_business_dates(d,**policy)
    if type(n) is not int or n==0 or abs(n)>len(days): raise ValueError("Invalid business day index")
    return days[n-1 if n>0 else n]

def month_business_days_remaining(d,**policy):
    return sum(day>d for day in month_business_dates(d,**policy))

def month_overlap_days(d,first,last):
    if first>last: raise ValueError("Invalid interval")
    return max(0,(min(month_end(d),last)-max(month_start(d),first)).days+1)

def month_billing_fraction(d,first,last):
    from fractions import Fraction
    return Fraction(month_overlap_days(d,first,last),month_days(d))
