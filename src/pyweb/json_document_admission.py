"""Opt-in strict JSON document intake for configuration and imports."""
import json
from math import isfinite


def admit_json_document(text, *, max_bytes=65536, max_depth=16, max_nodes=4096,
                        root_type=dict):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("Invalid byte budget")
    if type(max_depth) is not int or not 1 <= max_depth <= 64:
        raise ValueError("Invalid depth budget")
    if type(max_nodes) is not int or not 1 <= max_nodes <= 100000:
        raise ValueError("Invalid node budget")
    if root_type not in (dict, list):
        raise ValueError("Expected object or array root policy")
    if not isinstance(text, str):
        raise TypeError("Expected JSON text")
    if len(text.encode("utf-8")) > max_bytes:
        raise ValueError("JSON byte budget exceeded")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate object key")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("Invalid JSON constant")

    try:
        document = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds parser limit") from exc
    if type(document) is not root_type:
        raise ValueError("Unexpected JSON root")
    stack = [(document, 1)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > max_nodes or depth > max_depth:
            raise ValueError("JSON shape budget exceeded")
        if isinstance(node, dict):
            stack.extend((v, depth + 1) for v in node.values())
        elif isinstance(node, list):
            stack.extend((v, depth + 1) for v in node)
        elif isinstance(node, float) and not isfinite(node):
            raise ValueError("Nonfinite JSON number")
        elif isinstance(node, str):
            node.encode("utf-8")
    return document
