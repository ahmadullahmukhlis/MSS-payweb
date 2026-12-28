"""Validate versioned JSON envelopes by discriminator and payload schema. Use the returned Rule objects in FormRequest field lists."""
from .json_serialization import strict_loads


from .validation import Rule


def _parse(value):
    if not isinstance(value, str):
        return None
    try:
        doc = strict_loads(value, max_bytes=65536, max_depth=32)
    except (ValueError, RecursionError):
        return None
    return doc if type(doc) is dict else None


def tagged_body(tag, schemas):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return type(item.get(tag)) is str and item[tag] in schemas and set(item) == {tag, *schemas[item[tag]]}

    return Rule(check, "Invalid tagged body.")


def version_window(low, high):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return type(item.get("version")) is int and low <= item["version"] <= high and type(item.get("data")) is dict

    return Rule(check, "Invalid version window.")


def exclusive_body(variants):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(k in item for k in variants) == 1 and all(type(item[k]) is dict for k in variants if k in item)

    return Rule(check, "Invalid exclusive body.")


def metadata_namespace(prefix):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return type(item.get("meta")) is dict and all(k.startswith(prefix) and len(k) > len(prefix) for k in item["meta"])

    return Rule(check, "Invalid metadata namespace.")


def batch_identity(key):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        rows = item.get("data")
        if type(rows) is not list or not rows:
            return False
        ids = [r.get(key) for r in rows if type(r) is dict]
        return len(ids) == len(rows) and all(type(i) is str and i for i in ids) and len(set(ids)) == len(ids)

    return Rule(check, "Invalid batch identity.")
