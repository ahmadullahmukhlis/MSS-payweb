"""Stream bounded ORM resources as NDJSON, JSON arrays, byte batches, atomic in-memory exports and JSON text sequences."""


from .model_serialization import resource_json


def ndjson(rows, fields, *, limit=1000):
    if type(limit) is not int or not 1 <= limit <= 100000:
        raise ValueError("Invalid row limit")
    for index, row in enumerate(rows):
        if index >= limit:
            raise ValueError("Too many rows")
        yield resource_json(row, fields=fields).encode("utf-8") + b"\n"


def array_chunks(rows, fields, *, limit=1000):
    yield b"["
    for index, data in enumerate(ndjson(rows, fields, limit=limit)):
        yield (b"," if index else b"") + data[:-1]
    yield b"]"


def byte_batches(rows, fields, *, maximum, limit=1000):
    if type(maximum) is not int or maximum <= 0:
        raise ValueError("Invalid byte limit")
    buffer = bytearray()
    for line in ndjson(rows, fields, limit=limit):
        if len(line) > maximum:
            raise ValueError("Single record too large")
        if len(buffer) + len(line) > maximum:
            yield bytes(buffer)
            buffer.clear()
        buffer.extend(line)
    if buffer:
        yield bytes(buffer)


def export_bytes(rows, fields, *, maximum, limit=1000):
    batches = byte_batches(rows, fields, maximum=maximum, limit=limit)
    result = next(batches, b"")
    if next(batches, None) is not None:
        raise ValueError("Export exceeds limit")
    return result


def json_sequence(rows, fields, *, limit=1000):
    for line in ndjson(rows, fields, limit=limit):
        yield b"\x1e" + line
