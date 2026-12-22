from collections.abc import Mapping

def assert_keys(data,keys):
    missing=set(keys)-data.keys()
    assert not missing, f'Missing keys: {missing!r}'


def assert_exact_keys(data,keys):
    assert set(data)==set(keys), 'Mapping keys differ'


def assert_absent_keys(data,keys):
    assert not (set(keys)&data.keys()), 'Unexpected keys'


def assert_subset(data,expected):
    assert all(k in data and data[k]==v for k,v in expected.items()), 'Subset differs'


def assert_value_types(data,types):
    assert_keys(data,types)
    assert all(isinstance(data[k],t) for k,t in types.items()), 'Value type differs'


def assert_non_null(data,keys):
    keys=tuple(keys)
    assert_keys(data,keys)
    assert all(data[k] is not None for k in keys), 'Null value'


def assert_nested_value(data,path,expected):
    for key in path:
        assert isinstance(data,Mapping) and key in data, 'Missing path'
        data=data[key]
    assert data==expected, 'Nested value differs'


def assert_mapping_count(data,count):
    assert len(data)==count, 'Mapping count differs'


def assert_unique_values(data):
    values=list(data.values())
    assert all(v not in values[:i] for i,v in enumerate(values)), 'Duplicate values'


def assert_predicate_values(data,predicate):
    assert all(predicate(v) for v in data.values()), 'Value predicate failed'
