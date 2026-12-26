"""Strict ISO calendar dates for application settings."""
import re
from datetime import date,timedelta
def date_value(v):
    if type(v) is date: return v
    if isinstance(v,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v): return date.fromisoformat(v)
    raise ValueError("Expected ISO date")
def date_bounds(v,minimum,maximum):
    n,a,b=map(date_value,(v,minimum,maximum))
    if not a<=n<=b: raise ValueError("Date outside bounds")
    return n
def date_shift(v,days):
    if type(days) is not int: raise ValueError("Expected integer days")
    return date_value(v)+timedelta(days=days)
def date_distance(a,b): return (date_value(b)-date_value(a)).days
def date_format(v): return date_value(v).isoformat()
def date_range(a,b,*,limit=10000):
    count=date_distance(a,b)
    if type(limit) is not int or not 0<=limit<=10000 or not 0<=count<=limit: raise ValueError("Invalid date range")
    first=date_value(a)
    return tuple(first+timedelta(days=i) for i in range(count))
def date_clamp(v,minimum,maximum):
    n,a,b=map(date_value,(v,minimum,maximum))
    if a>b: raise ValueError("Reversed bounds")
    return min(b,max(a,n))
def date_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    return {k:date_value(v) for k,v in values.items()}
def date_optional(v): return None if v is None else date_value(v)
def date_overlap(a,b,c,d):
    a,b,c,d=map(date_value,(a,b,c,d))
    if a>b or c>d: raise ValueError("Reversed bounds")
    return max(0,(min(b,d)-max(a,c)).days)
