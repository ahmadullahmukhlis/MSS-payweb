from collections.abc import Mapping

def parse_fields(value, allowed, *, maximum=100, default=''):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1:
        raise ValueError("Invalid fieldset")
    if not isinstance(default,str):raise ValueError("Invalid default fieldset")
    if not value.strip():value=default
    if len(value)>16384:raise ValueError("Fieldset exceeds budget")
    if not value.strip():return ()
    fields=tuple(x.strip() for x in value.split(",",maximum))
    if len(fields)>maximum or len(set(fields))!=len(fields) or any(not f or f not in allowed for f in fields):
        raise ValueError("Invalid requested fields")
    return fields

def sparse_resource(resource,fields,*,strict=False):
    if type(strict) is not bool:raise ValueError('Invalid projection policy')
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError('Expected fields')
    fields=tuple(islice(fields,1001))
    if len(fields)>1000:raise ValueError('Too many fields')
    if not isinstance(resource,Mapping): raise TypeError("Expected resource mapping")
    if strict and any(field not in resource for field in fields):raise ValueError('Missing resource field')
    return {field:resource[field] for field in fields if field in resource}
