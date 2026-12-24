"""Convert decoded BSON Int64 values to ordinary JSON-safe integers.

Only exact PyMongo Int64 values are accepted; bool and unrelated numeric
subclasses are not silently coerced. Keep PyMongo an optional dependency.
"""
try:
    from bson.int64 import Int64
except ImportError:
    Int64=None


def scalar(value):
    return int(value) if Int64 is not None and type(value) is Int64 else value


def stored_version(value):
    value=scalar(value)
    if type(value) is not int or not 0<=value<2**53:
        raise ValueError("Invalid stored version")
    return value


def json_document(value,*,max_nodes=10000):
    if type(max_nodes) is not int or not 1<=max_nodes<=100000:
        raise ValueError("Invalid document node budget")
    remaining=max_nodes
    def walk(item,depth):
        nonlocal remaining
        remaining-=1
        if remaining<0 or depth>12:
            raise ValueError("Stored document complexity limit exceeded")
        if type(item) is dict:
            return {k:walk(v,depth+1) for k,v in item.items()}
        if type(item) is list:
            return [walk(v,depth+1) for v in item]
        return scalar(item)
    return walk(value,0)
