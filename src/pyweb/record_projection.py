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
