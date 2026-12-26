"""Calendar month settings with strict ISO month syntax."""
import re
from datetime import date
from calendar import monthrange
def month_value(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}",value): raise ValueError("Expected ISO month")
    return date.fromisoformat(value+"-01")
def month_shift(value,count):
    d=month_value(value)
    if type(count) is not int: raise ValueError("Invalid shift")
    y,m=divmod(d.year*12+d.month-1+count,12)
    return date(y,m+1,1).isoformat()[:7]
def month_distance(left,right):
    a,b=map(month_value,(left,right))
    return (b.year-a.year)*12+b.month-a.month
def month_start(value): return month_value(value)
def month_end(value):
    d=month_value(value)
    return d.replace(day=monthrange(d.year,d.month)[1])
def month_days(value): return month_end(value).day
def month_contains(value,day):
    return type(day) is date and month_start(value)<=day<=month_end(value)
def month_range(start,stop,*,limit=1200):
    n=month_distance(start,stop)
    if type(limit) is not int or not 0<=limit<=1200 or not 0<=n<=limit: raise ValueError("Invalid range")
    return tuple(month_shift(start,i) for i in range(n))
def month_quarter(value): return (month_value(value).month-1)//3+1
def month_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:month_value(v) for k,v in values.items()}
