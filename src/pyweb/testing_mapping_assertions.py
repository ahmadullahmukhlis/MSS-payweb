from collections.abc import Mapping

def assert_keys(data,keys):
    missing=set(keys)-data.keys()
    if not (not missing): raise AssertionError(f'Missing keys: {missing!r}')


def assert_exact_keys(data,keys):
    if not (set(data)==set(keys)): raise AssertionError('Mapping keys differ')


def assert_absent_keys(data,keys):
    if not (not (set(keys)&data.keys())): raise AssertionError('Unexpected keys')


def assert_subset(data,expected):
    if not (all(k in data and data[k]==v for k,v in expected.items())): raise AssertionError('Subset differs')


def assert_value_types(data,types):
    assert_keys(data,types)
    if not (all(isinstance(data[k],t) for k,t in types.items())): raise AssertionError('Value type differs')


def assert_non_null(data,keys):
    keys=tuple(keys)
    assert_keys(data,keys)
    if not (all(data[k] is not None for k in keys)): raise AssertionError('Null value')


def assert_nested_value(data,path,expected):
    for key in path:
        if not (isinstance(data,Mapping) and key in data): raise AssertionError('Missing path')
        data=data[key]
    if not (data==expected): raise AssertionError('Nested value differs')


def assert_mapping_count(data,count):
    if not (len(data)==count): raise AssertionError('Mapping count differs')


def assert_unique_values(data):
    values=list(data.values())
    if not (all(v not in values[:i] for i,v in enumerate(values))): raise AssertionError('Duplicate values')


def assert_predicate_values(data,predicate):
    if not (all(predicate(v) for v in data.values())): raise AssertionError('Value predicate failed')

def assert_mapping_path(data,path):
    if not isinstance(path,(tuple,list)) or not path: raise ValueError("Expected a nonempty path")
    for key in path:
        if not isinstance(data,Mapping) or key not in data: raise AssertionError("Missing mapping path")
        data=data[key]
    return data

def assert_mapping_path_absent(data,path):
    if not isinstance(path,(tuple,list)) or not path: raise ValueError("Expected a nonempty path")
    try: assert_mapping_path(data,path)
    except AssertionError: return
    raise AssertionError("Unexpected mapping path")

def assert_mapping_exact_types(data,types):
    assert_keys(data,types)
    for key,kind in types.items():
        if type(data[key]) is not kind: raise AssertionError("Exact value type differs")

def assert_mapping_disjoint(left,right):
    if set(left)&set(right): raise AssertionError("Overlapping keys")

def assert_mapping_unchanged(before,after,*,except_keys=()):
    ignored=set(except_keys)
    if {k:v for k,v in before.items() if k not in ignored}!={k:v for k,v in after.items() if k not in ignored}: raise AssertionError("Unexpected mapping change")

def assert_mapping_changes(before,after,*,added=(),removed=(),changed=()):
    a,b=set(before),set(after)
    if b-a!=set(added) or a-b!=set(removed) or {k for k in a&b if before[k]!=after[k]}!=set(changed): raise AssertionError("Mapping changes differ")

def assert_mapping_values_in(data,allowed):
    values=tuple(allowed)
    if any(v not in values for v in data.values()): raise AssertionError("Unexpected value")

def assert_mapping_key_order(data,expected):
    if tuple(data)!=tuple(expected): raise AssertionError("Mapping key order differs")

def assert_mapping_predicates(data,predicates):
    from inspect import isawaitable
    assert_keys(data,predicates)
    for k,predicate in predicates.items():
        if not callable(predicate): raise TypeError("Expected predicate")
        result=predicate(data[k])
        if isawaitable(result):
            if hasattr(result,"close"): result.close()
            raise TypeError("Expected synchronous predicate")
        if result is not True: raise AssertionError("Field predicate failed")

def assert_mapping_redacted(data,fields,*,marker='[REDACTED]'):
    assert_keys(data,fields)
    if any(data[k]!=marker for k in fields): raise AssertionError("Field is not redacted")
