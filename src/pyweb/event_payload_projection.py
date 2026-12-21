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

def exclude_payload(payload,fields):
    from itertools import islice
    if not isinstance(payload,Mapping) or len(payload)>1000 or isinstance(fields,(str,bytes)): raise ValueError('Invalid projection')
    rows=tuple(islice(fields,1001))
    if len(rows)>1000 or any(not isinstance(k,str) for k in rows): raise ValueError('Invalid fields')
    return project_payload(payload,[k for k in payload if k not in rows])

def rename_payload(payload,mapping,*,required=()):
    if not isinstance(mapping,Mapping) or len(mapping)>1000 or any(not isinstance(v,str) or not v for v in mapping.values()) or len(set(mapping.values()))!=len(mapping): raise ValueError('Invalid field mapping')
    return {mapping[k]:v for k,v in project_payload(payload,mapping,required=required).items()}

def project_with_defaults(payload,fields,defaults,*,required=()):
    if not isinstance(payload,Mapping) or not isinstance(defaults,Mapping) or len(defaults)>1000: raise ValueError('Invalid payload defaults')
    return project_payload({**defaults,**payload},fields,required=required)

def project_nested(payload,schemas):
    if not isinstance(schemas,Mapping) or len(schemas)>1000: raise ValueError('Invalid nested schema')
    root=project_payload(payload,schemas)
    return {k:project_payload(v,schemas[k]) for k,v in root.items()}

def projection_callback(fields,*,required=()):
    if not isinstance(fields,(list,tuple)) or not isinstance(required,(list,tuple)): raise ValueError('Expected finite schema')
    fields,required=tuple(fields),tuple(required);project_payload(dict.fromkeys(required),fields,required=required)
    return lambda payload:project_payload(payload,fields,required=required)

def project_batch(payloads,fields,*,required=(),maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(payloads,(tuple,list)) or len(payloads)>maximum: raise ValueError('Invalid batch')
    callback=projection_callback(fields,required=required)
    return tuple(callback(payload) for payload in payloads)

def project_checked(payload,fields,validators,*,required=()):
    if not isinstance(validators,Mapping) or len(validators)>1000 or any(not callable(fn) for fn in validators.values()): raise ValueError('Invalid validators')
    result=project_payload(payload,fields,required=required)
    for key,fn in validators.items():
        if key in result and fn(result[key]) is not True: raise ValueError('Invalid event field')
    return result

def project_transform(payload,mapping,*,required=()):
    if not isinstance(mapping,Mapping) or len(mapping)>1000 or any(not callable(fn) for fn in mapping.values()): raise ValueError('Invalid transforms')
    from .orm_tools import sync_call
    return {k:sync_call(mapping[k],v) for k,v in project_payload(payload,mapping,required=required).items()}

def projection_report(payload,fields,*,required=()):
    result=project_payload(payload,fields,required=required)
    return {'payload':result,'included':tuple(result),'excluded':tuple(k for k in payload if k not in result)}

def project_bounded_json(payload,fields,*,required=(),max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid byte budget')
    raw=json.dumps(project_payload(payload,fields,required=required),ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    if len(raw)>max_bytes: raise ValueError('Projection exceeds byte budget')
    return raw
