"""Build bounded resource indexes, grouped payloads, ordered lookup results, missing-key reports and identity-preserving diffs."""

from .model_serialization import resource_dict

from itertools import islice


def _records(rows, key, fields):
    for index, row in enumerate(islice(rows, 1001)):
        if index == 1000:
            raise ValueError("Resource limit exceeded")
        value = resource_dict(row, fields=[key]).get(key)
        if value is None:
            raise ValueError("Unavailable key")
        yield value, resource_dict(row, fields=fields)


def index_by(rows, key, fields):
    result = {}
    for identity, data in _records(rows, key, fields):
        if identity in result:
            raise ValueError("Duplicate key")
        result[identity] = data
    return result


def group_by(rows, key, fields):
    result = {}
    for identity, data in _records(rows, key, fields):
        result.setdefault(identity, []).append(data)
    return result


def _requested(keys):
    if not isinstance(keys, (tuple, list)) or len(keys) > 1000:
        raise ValueError("Invalid key list")
    return keys


def lookup(rows, key, fields, keys):
    indexed = index_by(rows, key, fields)
    return [indexed.get(k) for k in _requested(keys)]


def missing(rows, key, keys):
    indexed = index_by(rows, key, [])
    return list(dict.fromkeys(k for k in _requested(keys) if k not in indexed))


def changes(before, after, key, fields):
    old = index_by(before, key, fields)
    new = index_by(after, key, fields)
    return {"added": {k: v for k, v in new.items() if k not in old},
            "removed": [k for k in old if k not in new],
            "changed": {k: v for k, v in new.items() if k in old and old[k] != v}}
