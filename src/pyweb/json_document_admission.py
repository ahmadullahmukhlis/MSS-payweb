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


def admit_json_bytes(data,**limits):
    if not isinstance(data,bytes):
        raise TypeError("Expected JSON bytes")
    maximum=limits.get("max_bytes",65536)
    if type(maximum) is not int or not 1<=maximum<=1048576 or len(data)>maximum:
        raise ValueError("JSON byte budget exceeded")
    return admit_json_document(data.decode("utf-8"),**limits)

def admit_json_stream(stream,**limits):
    maximum=limits.get("max_bytes",65536)
    if type(maximum) is not int or not 1<=maximum<=1048576:
        raise ValueError("Invalid byte budget")
    return admit_json_bytes(stream.read(maximum+1),**limits)

def admit_json_file(path,**limits):
    with open(path,"rb") as stream:
        return admit_json_stream(stream,**limits)

def json_object_fields(text,*,required=(),allowed=None,**limits):
    doc=admit_json_document(text,root_type=dict,**limits)
    if not set(required)<=set(doc) or (allowed is not None and not set(doc)<=set(allowed)):
        raise ValueError("JSON object shape mismatch")
    return doc

def json_array_items(text,validator,**limits):
    from .orm_tools import sync_call
    if not callable(validator):
        raise TypeError("Expected validator")
    doc=admit_json_document(text,root_type=list,**limits)
    if any(sync_call(validator,item) is not True for item in doc):
        raise ValueError("JSON array item rejected")
    return doc

def canonical_json_document(value,**limits):
    if type(value) not in (dict,list):
        raise ValueError("Expected JSON object or array")
    text=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))
    admitted=admit_json_document(text,root_type=type(value),**limits)
    if admitted!=value:
        raise ValueError("Non-JSON input")
    return text

def json_document_digest(text,**limits):
    import hashlib
    doc=admit_json_document(text,**limits)
    return hashlib.sha256(canonical_json_document(doc,**{k:v for k,v in limits.items() if k!="root_type"}).encode("utf-8")).hexdigest()

def json_document_equal(left,right,**limits):
    a,b=admit_json_document(left,**limits),admit_json_document(right,**limits)
    return canonical_json_document(a)==canonical_json_document(b)

def json_document_shape(text,**limits):
    doc=admit_json_document(text,**limits)
    stack=[(doc,1)]
    count=depth=objects=arrays=0
    while stack:
        value,level=stack.pop()
        count+=1
        depth=max(depth,level)
        if isinstance(value,dict):
            objects+=1
            stack.extend((v,level+1) for v in value.values())
        elif isinstance(value,list):
            arrays+=1
            stack.extend((v,level+1) for v in value)
    return {"nodes":count,"depth":depth,"objects":objects,"arrays":arrays}

def json_document_is_valid(text,**limits):
    try:
        admit_json_document(text,**limits)
    except (TypeError,ValueError,UnicodeError,OverflowError):
        return False
    return True
