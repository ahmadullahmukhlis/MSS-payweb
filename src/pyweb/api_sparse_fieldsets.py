from collections.abc import Mapping

def parse_fields(value, allowed, *, maximum=100):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1:
        raise ValueError("Invalid fieldset")
    if not value.strip(): return ()
    fields=tuple(x.strip() for x in value.split(","))
    if len(fields)>maximum or len(set(fields))!=len(fields) or any(not f or f not in allowed for f in fields):
        raise ValueError("Invalid requested fields")
    return fields

def sparse_resource(resource,fields):
    if not isinstance(resource,Mapping): raise TypeError("Expected resource mapping")
    return {field:resource[field] for field in fields if field in resource}
