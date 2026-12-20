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
