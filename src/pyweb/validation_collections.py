from collections.abc import Mapping
def _array(value):
    if not isinstance(value,(list,tuple)):raise TypeError("Expected array")
    return value
def _count(n):
    if type(n) is not int or n<0:raise ValueError("Invalid item count")
    return n
def min_items(value,n):return len(_array(value))>=_count(n)
def max_items(value,n):return len(_array(value))<=_count(n)
def exact_items(value,n):return len(_array(value))==_count(n)
def unique_items(value):
    items=_array(value)
    return all(x not in items[:i] for i,x in enumerate(items))
def all_items(value,rule):return all(rule(x) for x in _array(value))
def any_item(value,rule):return any(rule(x) for x in _array(value))
def none_items(value,rule):return not any_item(value,rule)
def required_keys(value,keys):return isinstance(value,Mapping) and all(k in value for k in keys)
def allowed_keys(value,keys):return isinstance(value,Mapping) and set(value)<=set(keys)
def exact_keys(value,keys):return isinstance(value,Mapping) and set(value)==set(keys)
def distinct_by(value,key):return unique_items([key(x) for x in _array(value)])
def item_errors(value,rule):return [i for i,x in enumerate(_array(value)) if not rule(x)]


def duplicate_indices(value,*,key=lambda x:x):
    items=_array(value)
    if len(items)>10000 or not callable(key):raise ValueError("Invalid duplicate policy")
    seen=set();duplicates=[]
    for i,item in enumerate(items):
        k=key(item)
        try:
            if k in seen:duplicates.append(i)
            else:seen.add(k)
        except TypeError:raise ValueError("Expected hashable keys") from None
    return duplicates

def validate_count(value,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:raise ValueError("Invalid bounds")
    return minimum<=len(_array(value))<=maximum

def bounded_duplicate_indices(value,*,maximum=1000):
    items=_array(value)
    if type(maximum) is not int or not 1<=maximum<=10000 or len(items)>maximum:raise ValueError("Invalid item budget")
    return tuple(i for i,x in enumerate(items) if x in items[:i])

def missing_keys(value,keys):
    if not isinstance(value,Mapping):raise TypeError("Expected mapping")
    return tuple(dict.fromkeys(k for k in keys if k not in value))

def unexpected_keys(value,keys):
    if not isinstance(value,Mapping):raise TypeError("Expected mapping")
    allowed=set(keys)
    return tuple(k for k in value if k not in allowed)

def key_report(value,*,required=(),allowed=()):
    required=tuple(required);allowed=tuple(allowed)
    if not set(required)<=set(allowed):raise ValueError("Required key not allowed")
    missing=missing_keys(value,required);unexpected=unexpected_keys(value,allowed)
    return {"missing":missing,"unexpected":unexpected,"valid":not missing and not unexpected}

def matching_indices(value,rule):
    if not callable(rule):raise TypeError("Rule required")
    return tuple(i for i,x in enumerate(_array(value)) if rule(x) is True)

def exact_match_count(value,rule,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return len(matching_indices(value,rule))==count

def partition_items(value,rule):
    if not callable(rule):raise TypeError("Rule required")
    accepted=[];rejected=[]
    for i,item in enumerate(_array(value)):
        (accepted if rule(item) is True else rejected).append(i)
    return {"accepted":tuple(accepted),"rejected":tuple(rejected)}

def require_unique_by(value,key,*,maximum=1000):
    items=_array(value)
    if not callable(key):raise TypeError("Key required")
    if type(maximum) is not int or not 1<=maximum<=10000 or len(items)>maximum:raise ValueError("Invalid item budget")
    if bounded_duplicate_indices([key(x) for x in items],maximum=maximum):raise ValueError("Duplicate item key")
    return tuple(items)

def validate_records(value,*,required=(),allowed=(),maximum=1000):
    items=_array(value)
    if type(maximum) is not int or not 1<=maximum<=10000 or len(items)>maximum:raise ValueError("Invalid record budget")
    required=tuple(required);allowed=tuple(allowed)
    if not set(required)<=set(allowed):raise ValueError("Required key not allowed")
    return {i:(key_report(item,required=required,allowed=allowed) if isinstance(item,Mapping) else {"valid":False,"error":"Expected mapping"}) for i,item in enumerate(items)}
