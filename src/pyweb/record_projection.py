from collections.abc import Mapping
def project_record(record, fields, *, strict=True):
    if not isinstance(record,Mapping) or isinstance(fields,str): raise TypeError("Invalid projection")
    fields=tuple(fields)
    if any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    if strict and any(k not in record for k in fields): raise KeyError("Missing field")
    return {k:record[k] for k in fields if k in record}


def _field_names(fields):
    from itertools import islice
    if isinstance(fields, str):
        raise TypeError("Expected field selection")
    result = tuple(islice(fields, 1001))
    if len(result) > 1000 or any(not isinstance(k, str) or not k for k in result) or len(set(result)) != len(result):
        raise ValueError("Invalid field selection")
    return result


def project_records(records, fields, *, strict=True, maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 0 <= maximum <= 100000:
        raise ValueError("Invalid record budget")
    keys = _field_names(fields)
    rows = tuple(islice(records, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Record budget exceeded")
    return tuple(project_record(row, keys, strict=strict) for row in rows)


def exclude_record(record, fields):
    if not isinstance(record, Mapping):
        raise TypeError("Expected record")
    excluded = set(_field_names(fields))
    return {key: value for key, value in record.items() if key not in excluded}


def rename_record(record, mapping):
    if not isinstance(record, Mapping) or not isinstance(mapping, Mapping):
        raise TypeError("Expected mappings")
    _field_names(mapping)
    _field_names(mapping.values())
    if not set(mapping) <= set(record):
        raise KeyError("Unknown source field")
    result = {}
    for key, value in record.items():
        target = mapping.get(key, key)
        if target in result:
            raise ValueError("Renaming would collide")
        result[target] = value
    return result


def missing_record_fields(record, fields):
    if not isinstance(record, Mapping):
        raise TypeError("Expected record")
    return tuple(key for key in _field_names(fields) if key not in record)


def unexpected_record_fields(record, fields):
    if not isinstance(record, Mapping):
        raise TypeError("Expected record")
    allowed = set(_field_names(fields))
    return tuple(key for key in record if key not in allowed)


def require_record_shape(record, *, required, allowed):
    required, allowed = _field_names(required), _field_names(allowed)
    if not set(required) <= set(allowed):
        raise ValueError("Required fields must be allowed")
    if missing_record_fields(record, required) or unexpected_record_fields(record, allowed):
        raise ValueError("Record shape mismatch")
    return dict(record)


def redact_record(record, fields, *, replacement="[REDACTED]"):
    if not isinstance(record, Mapping):
        raise TypeError("Expected record")
    selected = set(_field_names(fields))
    return {key: replacement if key in selected else value for key, value in record.items()}


def project_detached(record, fields, *, strict=True):
    from copy import deepcopy
    return deepcopy(project_record(record, _field_names(fields), strict=strict))


def project_defaults(record, defaults):
    if not isinstance(defaults, Mapping):
        raise TypeError("Expected defaults mapping")
    keys = _field_names(defaults)
    projected = project_record(record, keys, strict=False)
    return {key: projected.get(key, defaults[key]) for key in keys}


def record_changes(before, after, fields):
    if not isinstance(before, Mapping) or not isinstance(after, Mapping):
        raise TypeError("Expected records")
    result = {}
    for key in _field_names(fields):
        left, right = key in before, key in after
        if left != right or (left and right and (type(before[key]) is not type(after[key]) or before[key] != after[key])):
            result[key] = {"before_present": left, "after_present": right,
                           "before": before.get(key), "after": after.get(key)}
    return result

def record_type_report(record,schema):
    if not isinstance(record,Mapping) or not isinstance(schema,Mapping) or any(not isinstance(t,type) for t in schema.values()): raise TypeError("Invalid schema")
    keys=_field_names(schema)
    return {"missing":tuple(k for k in keys if k not in record),"invalid":tuple(k for k in keys if k in record and type(record[k]) is not schema[k])}

def record_require_types(record,schema):
    if any(record_type_report(record,schema).values()): raise ValueError("Record type mismatch")
    return project_detached(record,schema)

def record_transform(record,transforms):
    from .orm_tools import sync_call
    from copy import deepcopy
    if not isinstance(transforms,Mapping) or any(not callable(v) for v in transforms.values()): raise TypeError("Invalid transforms")
    result=deepcopy(dict(record)); keys=_field_names(transforms)
    for k in keys: result[k]=sync_call(transforms[k],result[k])
    return result

def record_authorized(record,fields,*,actor,authorize):
    from .orm_tools import sync_call
    keys=_field_names(fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys): raise PermissionError("Field denied")
    return project_detached(record,keys)

def record_partition_fields(record,fields):
    keys=_field_names(fields)
    return {"selected":project_detached(record,keys,strict=False),"remaining":exclude_record(record,keys)}

def record_merge_disjoint(left,right):
    from copy import deepcopy
    if not isinstance(left,Mapping) or not isinstance(right,Mapping) or left.keys()&right.keys(): raise ValueError("Record field collision")
    return deepcopy({**left,**right})

def record_require_constant(record,expected):
    if not isinstance(expected,Mapping) or any(k not in record or type(record[k]) is not type(v) or record[k]!=v for k,v in expected.items()): raise ValueError("Record constant mismatch")
    return project_detached(record,record)

def record_group_by(records,field,*,maximum=1000):
    from itertools import islice
    from copy import deepcopy
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid budget")
    result={}
    for i,row in enumerate(islice(records,maximum+1)):
        if i==maximum: raise ValueError("Record budget exceeded")
        result.setdefault(row[field],[]).append(deepcopy(dict(row)))
    return result

def record_unique_index(records,fields,*,maximum=1000):
    from itertools import islice
    from copy import deepcopy
    keys=_field_names(fields)
    if not keys or type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid index policy")
    result={}
    for i,row in enumerate(islice(records,maximum+1)):
        if i==maximum: raise ValueError("Record budget exceeded")
        key=tuple(row[k] for k in keys)
        if key in result: raise ValueError("Duplicate identity")
        result[key]=deepcopy(dict(row))
    return result

def record_validate_batch(records,schema,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 0<=maximum<=100000: raise ValueError("Invalid budget")
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Record budget exceeded")
    return tuple(record_require_types(row,schema) for row in rows)
