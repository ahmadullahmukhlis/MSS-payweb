from collections.abc import Mapping
from copy import deepcopy

def project_payload(payload, fields, *, required=()):
    if not isinstance(payload,Mapping) or isinstance(fields,(str,bytes)) or isinstance(required,(str,bytes)):
        raise TypeError("Invalid projection")
    from itertools import islice
    fields=tuple(islice(fields,1001))
    required=tuple(islice(required,1001))
    if len(fields)>1000 or len(required)>1000:raise ValueError('Projection exceeds budget')
    if any(not isinstance(k,str) or not k for k in fields+required) or len(set(fields))!=len(fields) or not set(required)<=set(fields):
        raise ValueError("Invalid projection schema")
    if any(k not in payload for k in required): raise ValueError("Required event field missing")
    return {key:deepcopy(payload[key]) for key in fields if key in payload}
