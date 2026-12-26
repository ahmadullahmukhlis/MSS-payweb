"""Strict minute-resolution local clock configuration."""
import re
from datetime import time

def clock_minutes(value):
    if type(value) is int and 0<=value<1440: return value
    if isinstance(value,str) and re.fullmatch(r"[0-9]{2}:[0-9]{2}",value):
        h,m=map(int,value.split(":"))
        if h<24 and m<60: return h*60+m
    raise ValueError("Invalid local clock")
def clock_format(value):
    h,m=divmod(clock_minutes(value),60)
    return f"{h:02d}:{m:02d}"
def clock_time(value):
    h,m=divmod(clock_minutes(value),60)
    return time(h,m)
def clock_from_time(value):
    if not isinstance(value,time) or value.tzinfo is not None or value.second or value.microsecond: raise ValueError("Expected naive whole-minute time")
    return value.hour*60+value.minute
def clock_shift(value,minutes):
    if type(minutes) is not int: raise ValueError("Invalid shift")
    return (clock_minutes(value)+minutes)%1440
def clock_distance(start,end): return (clock_minutes(end)-clock_minutes(start))%1440
def clock_contains(start,end,value):
    return clock_distance(start,value)<clock_distance(start,end)
def clock_slots(start,end,step):
    if type(step) is not int or not 1<=step<=1440: raise ValueError("Invalid step")
    return tuple(clock_shift(start,i) for i in range(0,clock_distance(start,end),step))
def clock_midpoint(start,end): return clock_shift(start,clock_distance(start,end)//2)
def clock_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:clock_minutes(v) for k,v in values.items()}
