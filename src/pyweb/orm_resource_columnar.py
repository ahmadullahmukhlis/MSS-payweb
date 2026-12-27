"""Produce compact column vectors, sparse null indexes, dictionary encodings, row reconstruction and resource transposition."""

from .model_serialization import resource_dict

from itertools import islice


def columns(rows, fields):
    if not isinstance(fields, (list, tuple)) or not 1 <= len(fields) <= 100 or len(set(fields)) != len(fields):
        raise ValueError("Expected distinct fields")
    result = {}
    for i, row in enumerate(islice(rows, 1001)):
        if i == 1000:
            raise ValueError("Too many rows")
        data = resource_dict(row, fields=fields)
        if not data or (i and data.keys() != result.keys()):
            raise ValueError("Inconsistent visible schema")
        for key, value in data.items():
            result.setdefault(key, []).append(value)
    return result


def null_positions(rows, fields):
    return {k: [i for i, v in enumerate(values) if v is None]
            for k, values in columns(rows, fields).items()}


def dictionary_encode(rows, field):
    values = columns(rows, [field]).get(field, [])
    keys = dict.fromkeys(values)
    indexes = {v: i for i, v in enumerate(keys)}
    return list(keys), [indexes[v] for v in values]


def reconstruct(vectors):
    if len({len(v) for v in vectors.values()}) > 1:
        raise ValueError("Ragged columns")
    return [dict(zip(vectors, row)) for row in zip(*vectors.values())]


def matrix(rows, fields):
    vectors = columns(rows, fields)
    keys = [k for k in fields if k in vectors]
    return keys, list(zip(*(vectors[k] for k in keys)))
