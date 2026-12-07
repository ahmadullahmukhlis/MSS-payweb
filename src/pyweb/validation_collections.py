from collections.abc import Mapping
def _array(value):
    if not isinstance(value,(list,tuple)):raise TypeError("Expected array")
    return value
def min_items(value,n):return len(_array(value))>=n
def max_items(value,n):return len(_array(value))<=n
def exact_items(value,n):return len(_array(value))==n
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
