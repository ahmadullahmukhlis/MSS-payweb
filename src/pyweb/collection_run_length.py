"""Bounded run-length utilities for ordered collections."""
from itertools import groupby, islice, repeat

def encode_runs(values, *, limit=100000):
    if type(limit) is not int or not 0<=limit<=100000: raise ValueError("Invalid limit")
    items=list(islice(values,limit+1))
    if len(items)>limit: raise ValueError("Input limit exceeded")
    return tuple((key,sum(1 for _ in group)) for key,group in groupby(items))

def validate_runs(runs, *, limit=100000):
    if type(limit) is not int or not 0<=limit<=100000: raise ValueError("Invalid limit")
    result=[]; total=0
    for pair in islice(runs,limit+1):
        if not isinstance(pair,(tuple,list)) or len(pair)!=2: raise ValueError("Invalid run")
        value,count=pair
        if type(count) is not int or count<1: raise ValueError("Invalid count")
        total+=count
        if total>limit: raise ValueError("Expanded limit exceeded")
        result.append((value,count))
    return tuple(result)

def decode_runs(runs, **kwargs):
    return tuple(item for value,count in validate_runs(runs,**kwargs) for item in repeat(value,count))

def normalize_runs(runs):
    result=[]
    for value,count in validate_runs(runs):
        if result and result[-1][0]==value:
            result[-1]=(value,result[-1][1]+count)
        else: result.append((value,count))
    return tuple(result)

def run_total(runs): return sum(count for _,count in validate_runs(runs))

def longest_run(runs):
    return max(normalize_runs(runs),key=lambda row:row[1],default=None)

def reverse_runs(runs): return tuple(reversed(normalize_runs(runs)))

def concat_runs(left,right):
    return normalize_runs((*validate_runs(left),*validate_runs(right)))

def slice_runs(runs,start,stop):
    if type(start) is not int or type(stop) is not int or not 0<=start<=stop: raise ValueError("Invalid slice")
    result=[]; offset=0
    for value,count in normalize_runs(runs):
        length=max(0,min(stop,offset+count)-max(start,offset))
        if length: result.append((value,length))
        offset+=count
    return tuple(result)

def run_at(runs,index):
    if type(index) is not int or index<0: raise IndexError(index)
    for value,count in validate_runs(runs):
        if index<count: return value
        index-=count
    raise IndexError(index)
