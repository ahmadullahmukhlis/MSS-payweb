"""Fixed UTC offset configuration with minute precision."""
import re
from datetime import datetime,timedelta,timezone
def offset_minutes(value):
    if type(value) is int: minutes=value
    elif isinstance(value,str) and value in ("Z","UTC"): minutes=0
    elif isinstance(value,str) and (m:=re.fullmatch(r"([+-])([0-9]{2}):([0-9]{2})",value)):
        if int(m[3])>=60: raise ValueError("Invalid minutes")
        minutes=(int(m[2])*60+int(m[3]))*(-1 if m[1]=="-" else 1)
    else: raise ValueError("Invalid UTC offset")
    if not -840<=minutes<=840: raise ValueError("Offset exceeds fourteen hours")
    return minutes
def offset_format(value):
    n=offset_minutes(value); h,m=divmod(abs(n),60)
    return f"{'-' if n<0 else '+'}{h:02d}:{m:02d}"
def offset_zone(value): return timezone(timedelta(minutes=offset_minutes(value)))
def offset_delta(value): return timedelta(minutes=offset_minutes(value))
def offset_difference(left,right): return offset_minutes(left)-offset_minutes(right)
def offset_is_utc(value): return offset_minutes(value)==0
def offset_convert(value,target):
    if not isinstance(value,datetime) or value.utcoffset() is None: raise ValueError("Aware datetime required")
    return value.astimezone(offset_zone(target))
def offset_attach(value,target):
    if not isinstance(value,datetime) or value.tzinfo is not None: raise ValueError("Naive datetime required")
    return value.replace(tzinfo=offset_zone(target))
def offset_from_datetime(value):
    if not isinstance(value,datetime) or (delta:=value.utcoffset()) is None: raise ValueError("Aware datetime required")
    if delta.microseconds or delta.total_seconds()%60: raise ValueError("Subminute offset")
    return offset_minutes(int(delta.total_seconds()//60))
def offset_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    return {key:offset_minutes(value) for key,value in values.items()}
