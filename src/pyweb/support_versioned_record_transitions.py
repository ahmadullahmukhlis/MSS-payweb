from copy import deepcopy

def _check(record):
    if type(record.get('version')) is not int or record['version']<0 or 'data' not in record: raise ValueError('Invalid versioned record')
    return record

def record_create(data):
    return {'version':0,'data':deepcopy(data)}


def record_version(record):
    return _check(record)['version']


def record_snapshot(record):
    return deepcopy(_check(record))


def record_matches(record,expected):
    return type(expected) is int and record_version(record)==expected


def record_require(record,expected):
    if not record_matches(record,expected): raise ValueError('Version conflict')
    return record_snapshot(record)


def record_replace(record,expected,data):
    record_require(record,expected)
    return {'version':expected+1,'data':deepcopy(data)}


def record_transform(record,expected,callback):
    snapshot=record_require(record,expected)
    return record_replace(snapshot,expected,callback(snapshot['data']))


def record_patch(record,expected,patch):
    snapshot=record_require(record,expected)
    if not isinstance(snapshot['data'],dict): raise TypeError('Mapping required')
    snapshot['data'].update(deepcopy(patch))
    return record_replace(snapshot,expected,snapshot['data'])


def record_compare(left,right):
    return (record_version(left)>record_version(right))-(record_version(left)<record_version(right))


def record_is_successor(before,after):
    return record_version(after)==record_version(before)+1


def record_data(record):
    return deepcopy(_check(record)["data"])

def record_update_if(record,expected,predicate,callback):
    from .orm_tools import sync_call
    data=record_data(record_require(record,expected))
    if not callable(predicate) or not callable(callback):
        raise TypeError("Expected callbacks")
    if sync_call(predicate,deepcopy(data)) is not True:
        return None
    return record_replace(record,expected,sync_call(callback,data))

def record_merge_patch(record,expected,patch):
    from .support_json_merge_patch_contract import merge_patch
    return record_replace(record,expected,merge_patch(record_data(record_require(record,expected)),patch))

def record_update_path(record,expected,path,value):
    from .support_mapping_path_mutation import path_set
    data=record_data(record_require(record,expected))
    if not isinstance(data,dict):
        raise TypeError("Expected mapping data")
    return record_replace(record,expected,path_set(data,path,value))

def record_remove_path(record,expected,path):
    from .support_mapping_path_mutation import path_remove,path_require
    data=record_data(record_require(record,expected))
    if not isinstance(data,dict):
        raise TypeError("Expected mapping data")
    path_require(data,path)
    return record_replace(record,expected,path_remove(data,path))

def record_replace_if_changed(record,expected,data):
    old=record_require(record,expected)
    if type(old["data"]) is type(data) and old["data"]==data:
        return old
    return record_replace(record,expected,data)

def record_require_successor(before,after):
    if not record_is_successor(before,after):
        raise ValueError("Nonconsecutive record version")
    return record_snapshot(after)

def record_history(records,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid history budget")
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum:
        raise ValueError("History budget exceeded")
    result=tuple(record_snapshot(r) for r in rows)
    for before,after in zip(result,result[1:]):
        record_require_successor(before,after)
    return result

def record_at_version(records,version,*,maximum=1000):
    if type(version) is not int or version<0:
        raise ValueError("Invalid version")
    for record in record_history(records,maximum=maximum):
        if record_version(record)==version:
            return record
    raise KeyError(version)

def record_replay(record,expected,callbacks,*,maximum=100):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid replay budget")
    selected=tuple(islice(callbacks,maximum+1))
    if len(selected)>maximum or any(not callable(fn) for fn in selected):
        raise ValueError("Invalid replay callbacks")
    result=record_require(record,expected)
    for callback in selected:
        result=record_replace(result,record_version(result),sync_call(callback,record_data(result)))
    return result
