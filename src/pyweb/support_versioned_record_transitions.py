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
