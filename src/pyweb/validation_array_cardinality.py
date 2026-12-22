from collections.abc import Sequence
def array_cardinality(value, *, minimum=0, maximum=1000, item_rule=None):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:
        raise ValueError("Invalid array bounds")
    if item_rule is not None and not callable(item_rule):
        raise TypeError("Expected callable rule")
    if not isinstance(value,Sequence) or isinstance(value,(str,bytes,bytearray)):
        return False
    return minimum<=len(value)<=maximum and (item_rule is None or all(item_rule(item) for item in value))

def array_exact(value,count,*,item_rule=None):
    return array_cardinality(value,minimum=count,maximum=count,item_rule=item_rule)

def array_nonempty(value,*,maximum=1000):
    return array_cardinality(value,minimum=1,maximum=maximum)

def array_distinct(value,*,key=None,maximum=1000):
    if key is not None and not callable(key): raise TypeError('Expected key callback')
    if not array_cardinality(value,maximum=maximum): return False
    seen=set()
    for item in value:
        k=item if key is None else key(item)
        try:
            if k in seen: return False
            seen.add(k)
        except TypeError: raise ValueError('Distinct keys must be hashable') from None
    return True

def array_contains_all(value,required,*,maximum=1000):
    if not array_cardinality(required,maximum=maximum): raise ValueError('Invalid required values')
    return array_cardinality(value,maximum=maximum) and all(item in value for item in required)

def array_contains_any(value,required,*,maximum=1000):
    if not array_cardinality(required,maximum=maximum): raise ValueError('Invalid required values')
    return array_cardinality(value,maximum=maximum) and any(item in value for item in required)

def array_matches_count(value,rule,*,minimum=0,maximum=1000):
    if not callable(rule) or type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=1000: raise ValueError('Invalid match policy')
    return array_cardinality(value,maximum=1000) and minimum<=sum(rule(v) is True for v in value)<=maximum

def array_tuple_rules(value,rules):
    if not isinstance(rules,(tuple,list)) or len(rules)>1000 or any(not callable(r) for r in rules): raise ValueError('Invalid positional rules')
    return array_exact(value,len(rules)) and all(rule(item) is True for rule,item in zip(rules,value))

def array_sorted(value,*,key=None,reverse=False,strict=False,maximum=1000):
    if (key is not None and not callable(key)) or type(reverse) is not bool or type(strict) is not bool: raise ValueError('Invalid sort policy')
    if not array_cardinality(value,maximum=maximum): return False
    rows=list(value) if key is None else [key(x) for x in value]
    return all((a>b if strict else a>=b) if reverse else (a<b if strict else a<=b) for a,b in zip(rows,rows[1:]))

def array_invalid_indices(value,rule,*,maximum=1000):
    if not callable(rule) or not array_cardinality(value,maximum=maximum): raise ValueError('Invalid array rule')
    return tuple(i for i,item in enumerate(value) if rule(item) is not True)

def array_require(value,**policy):
    if not array_cardinality(value,**policy): raise ValueError('Array cardinality or item rule failed')
    return tuple(value)

def array_contains_none(value,forbidden,*,maximum=1000):
    if not array_cardinality(forbidden,maximum=maximum): raise ValueError('Invalid forbidden values')
    return array_cardinality(value,maximum=maximum) and all(item not in value for item in forbidden)

def array_all(value,rule,*,maximum=1000):
    if not callable(rule): raise TypeError('Expected rule')
    return array_cardinality(value,maximum=maximum) and all(rule(item) is True for item in value)

def array_any(value,rule,*,maximum=1000):
    if not callable(rule): raise TypeError('Expected rule')
    return array_cardinality(value,maximum=maximum) and any(rule(item) is True for item in value)

def array_none(value,rule,*,maximum=1000):
    if not callable(rule): raise TypeError('Expected rule')
    return array_cardinality(value,maximum=maximum) and not any(rule(item) is True for item in value)

def array_match_indices(value,rule,*,maximum=1000):
    if not callable(rule) or not array_cardinality(value,maximum=maximum): raise ValueError('Invalid array rule')
    return tuple(i for i,item in enumerate(value) if rule(item) is True)

def array_distinct_strict(value,*,maximum=1000):
    if not array_cardinality(value,maximum=maximum): return False
    return all(not any(type(x) is type(y) and x==y for y in value[:i]) for i,x in enumerate(value))

def array_same_length(left,right,*,maximum=1000):
    return array_cardinality(left,maximum=maximum) and array_cardinality(right,maximum=maximum) and len(left)==len(right)

def array_prefix(value,prefix,*,maximum=1000):
    if not array_cardinality(prefix,maximum=maximum): raise ValueError('Invalid prefix')
    return array_cardinality(value,maximum=maximum) and tuple(value[:len(prefix)])==tuple(prefix)

def array_suffix(value,suffix,*,maximum=1000):
    if not array_cardinality(suffix,maximum=maximum): raise ValueError('Invalid suffix')
    return array_cardinality(value,maximum=maximum) and (not suffix or tuple(value[-len(suffix):])==tuple(suffix))

def array_adjacent(value,rule,*,maximum=1000):
    if not callable(rule): raise TypeError('Expected rule')
    return array_cardinality(value,maximum=maximum) and all(rule(a,b) is True for a,b in zip(value,value[1:]))

def array_strict_types(value,allowed,*,maximum=1000):
    if not isinstance(allowed,tuple) or not allowed or any(not isinstance(t,type) for t in allowed): raise ValueError("Invalid type policy")
    return array_cardinality(value,maximum=maximum) and all(type(v) in allowed for v in value)

def array_checked_items(value,rule,*,minimum=0,maximum=1000):
    from .orm_tools import sync_call
    if not callable(rule): raise TypeError("Expected rule")
    return array_cardinality(value,minimum=minimum,maximum=maximum) and all(sync_call(rule,v) is True for v in value)

def array_partition_indices(value,rule,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(rule) or not array_cardinality(value,maximum=maximum): raise ValueError("Invalid array policy")
    yes,no=[],[]
    for i,v in enumerate(value): (yes if sync_call(rule,v) is True else no).append(i)
    return {"matched":tuple(yes),"rejected":tuple(no)}

def array_validation_report(value,rule,*,maximum=1000):
    p=array_partition_indices(value,rule,maximum=maximum)
    return {"count":len(value),"valid":not p["rejected"],**p}

def array_matrix_shape(value,*,maximum_rows=100,maximum_columns=100):
    if not array_cardinality(value,maximum=maximum_rows): raise ValueError("Invalid matrix")
    width=len(value[0]) if value and array_cardinality(value[0],maximum=maximum_columns) else 0
    if any(not array_cardinality(row,minimum=width,maximum=width) for row in value) or width>maximum_columns: raise ValueError("Nonrectangular matrix")
    return len(value),width

def array_matrix_require(value,rows,columns):
    if type(rows) is not int or type(columns) is not int or not 0<=rows<=1000 or not 0<=columns<=1000: raise ValueError("Invalid dimensions")
    if array_matrix_shape(value,maximum_rows=rows,maximum_columns=columns)!=(rows,columns): raise ValueError("Unexpected dimensions")
    return tuple(tuple(row) for row in value)

def array_equal_strict(left,right,*,maximum=1000):
    return array_same_length(left,right,maximum=maximum) and all(type(a) is type(b) and a==b for a,b in zip(left,right))

def array_require_sequence(value,expected,*,maximum=1000):
    if not array_equal_strict(value,expected,maximum=maximum): raise ValueError("Unexpected sequence")
    return tuple(value)

def array_pairwise_rule(left,right,rule,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(rule): raise TypeError("Expected rule")
    return array_same_length(left,right,maximum=maximum) and all(sync_call(rule,a,b) is True for a,b in zip(left,right))

def array_require_distinct(value,*,maximum=1000):
    if not array_distinct_strict(value,maximum=maximum): raise ValueError("Repeated array item")
    return tuple(value)
