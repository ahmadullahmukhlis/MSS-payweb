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


def projection_schema(fields,*,required=()):
    if not isinstance(fields,(tuple,list)) or not isinstance(required,(tuple,list)): raise ValueError('Expected finite fields')
    project_payload(dict.fromkeys(required),fields,required=required)
    return {'fields':tuple(fields),'required':tuple(required)}


def project_schema(payload,schema):
    if not isinstance(schema,dict) or set(schema)!={'fields','required'}: raise ValueError('Invalid schema')
    return project_payload(payload,**projection_schema(**schema))


def projection_intersection(left,right):
    a,b=(projection_schema(**v) for v in (left,right));fields=tuple(k for k in a['fields'] if k in b['fields']);required=tuple(k for k in fields if k in a['required'] or k in b['required'])
    return projection_schema(fields,required=required)


def projection_union(left,right):
    a,b=(projection_schema(**v) for v in (left,right))
    return projection_schema(list(dict.fromkeys((*a['fields'],*b['fields']))),required=list(dict.fromkeys((*a['required'],*b['required']))))


def projection_required_nonnull(payload,schema):
    rows=project_schema(payload,schema)
    if any(rows[k] is None for k in schema['required']): raise ValueError('Null required field')
    return rows


def projection_public_payload(payload,schema,*,denied):
    if not isinstance(denied,(list,tuple,set,frozenset)): raise ValueError('Invalid denied fields')
    rows=project_schema(payload,schema)
    if set(rows)&set(denied): raise PermissionError('Projection contains denied fields')
    return rows


def projection_pipeline(payload,*schemas):
    if not 1<=len(schemas)<=20: raise ValueError('Invalid pipeline')
    for schema in schemas: payload=project_schema(payload,schema)
    return payload


def project_event_handler(handler,schema,*,denied=()):
    from .orm_tools import sync_call
    if not callable(handler): raise TypeError('Expected handler')
    schema=projection_schema(**schema);denied=tuple(denied)
    return lambda payload:sync_call(handler,projection_public_payload(payload,schema,denied=denied))


def project_event_routes(payload,schemas):
    if not isinstance(schemas,Mapping) or len(schemas)>100: raise ValueError('Invalid schemas')
    return {k:project_schema(payload,v) for k,v in schemas.items()}


def project_event_dispatch(payload,schemas,handlers,*,authorize):
    from .orm_tools import sync_call
    rows=project_event_routes(payload,schemas)
    if not isinstance(handlers,Mapping) or rows.keys()!=handlers.keys() or any(not callable(v) for v in handlers.values()) or not callable(authorize): raise ValueError('Invalid dispatch')
    return {k:sync_call(handlers[k],v) for k,v in rows.items() if sync_call(authorize,k,deepcopy(v)) is True}

def projection_optional_fields(schema):
    schema=projection_schema(**schema)
    return tuple(k for k in schema['fields'] if k not in schema['required'])

def projection_missing_required(payload,schema):
    schema=projection_schema(**schema)
    if not isinstance(payload,Mapping): raise TypeError('Expected mapping')
    return tuple(k for k in schema['required'] if k not in payload)

def projection_unknown_fields(payload,schema):
    schema=projection_schema(**schema)
    if not isinstance(payload,Mapping) or len(payload)>1000: raise ValueError('Invalid payload')
    return tuple(k for k in payload if k not in schema['fields'])

def projection_strict(payload,schema):
    if projection_unknown_fields(payload,schema): raise ValueError('Unexpected fields')
    return project_schema(payload,schema)

def projection_without(schema,fields):
    schema=projection_schema(**schema)
    if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(k not in schema['fields'] for k in fields): raise ValueError('Unknown field')
    if set(fields)&set(schema['required']): raise ValueError('Cannot remove required field')
    return projection_schema([k for k in schema['fields'] if k not in fields],required=schema['required'])

def projection_require_fields(schema,fields):
    schema=projection_schema(**schema)
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(k not in schema['fields'] for k in fields): raise ValueError('Unknown field')
    return projection_schema(schema['fields'],required=tuple(dict.fromkeys((*schema['required'],*fields))))

def projection_schema_diff(before,after):
    a,b=(projection_schema(**x) for x in (before,after))
    return {'added':tuple(k for k in b['fields'] if k not in a['fields']),'removed':tuple(k for k in a['fields'] if k not in b['fields']),'new_required':tuple(k for k in b['required'] if k not in a['required']),'relaxed':tuple(k for k in a['required'] if k not in b['required'])}

def projection_rename_schema(schema,mapping):
    schema=projection_schema(**schema)
    if not isinstance(mapping,Mapping) or not mapping.keys()<=set(schema['fields']) or any(not isinstance(v,str) or not v for v in mapping.values()): raise ValueError('Invalid mapping')
    return projection_schema([mapping.get(k,k) for k in schema['fields']],required=[mapping.get(k,k) for k in schema['required']])

def project_schema_batch(payloads,schema,*,maximum=100):
    schema=projection_schema(**schema)
    return project_batch(payloads,**schema,maximum=maximum)

def projection_admission_report(payload,schema):
    missing=projection_missing_required(payload,schema);unknown=projection_unknown_fields(payload,schema)
    return {'missing':missing,'unknown':unknown,'valid':not missing and not unknown}

def typed_projection_contract(schema,types,transforms=None):
    schema=projection_schema(**schema);transforms={} if transforms is None else transforms
    if not isinstance(types,dict) or not types.keys()<=set(schema["fields"]) or any(not isinstance(v,type) for v in types.values()) or not isinstance(transforms,dict) or not transforms.keys()<=set(schema["fields"]) or any(not callable(v) for v in transforms.values()):raise ValueError("Invalid typed contract")
    return {"schema":schema,"types":dict(types),"transforms":dict(transforms)}

def typed_projection_validate(payload,contract):
    contract=typed_projection_contract(**contract);row=project_schema(payload,contract["schema"])
    if any(type(row[k]) is not t for k,t in contract["types"].items() if k in row):raise ValueError("Invalid event type")
    return row

def typed_projection_apply(payload,contract):
    from .orm_tools import sync_call
    contract=typed_projection_contract(**contract);row=typed_projection_validate(payload,contract)
    return {k:sync_call(contract["transforms"][k],v) if k in contract["transforms"] else v for k,v in row.items()}

def typed_projection_encode(payload,contract,*,maximum=65536):
    import json
    if type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError("Invalid budget")
    raw=json.dumps(typed_projection_apply(payload,contract),allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
    if len(raw)>maximum:raise ValueError("Projection exceeds budget")
    return raw

def typed_projection_batch(payloads,contract,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid batch")
    rows=tuple(islice(payloads,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch too large")
    return tuple(typed_projection_apply(v,contract) for v in rows)

def typed_projection_report(payload,contract):
    row=typed_projection_validate(payload,contract)
    return {"included":tuple(row),"types":{k:type(v).__name__ for k,v in row.items()}}

def typed_projection_registry(contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=100:raise ValueError("Invalid contracts")
    return {k:typed_projection_contract(**v) for k,v in contracts.items()}

def typed_projection_named(payload,contracts,name):
    return typed_projection_apply(payload,typed_projection_registry(contracts)[name])

def typed_projection_authorized(payload,contract,*,actor,authorize):
    from .orm_tools import sync_call
    row=typed_projection_validate(payload,contract)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in row):raise PermissionError("Projection denied")
    return typed_projection_apply(row,contract)

def typed_projection_handler(handler,contract):
    from .orm_tools import sync_call
    if not callable(handler):raise TypeError("Expected handler")
    contract=typed_projection_contract(**contract)
    return lambda payload:sync_call(handler,typed_projection_apply(payload,contract))


async def async_typed_projection_apply(payload,contract,*,actor,authorize):
    """Authorize every included field before executing any transform."""
    from inspect import isawaitable
    contract=typed_projection_contract(**contract)
    row=typed_projection_validate(payload,contract)
    if actor is None or not callable(authorize):
        raise PermissionError("Projection denied")
    for key in row:
        result=authorize(actor,key)
        if isawaitable(result):result=await result
        if result is not True:raise PermissionError("Projection denied")
    output={}
    for key,value in row.items():
        if key in contract["transforms"]:
            value=contract["transforms"][key](value)
            if isawaitable(value):value=await value
        output[key]=value
    return output


async def async_typed_projection_encode(payload,contract,*,actor,authorize,maximum=65536):
    import json
    if type(maximum) is not int or not 1<=maximum<=1048576:
        raise ValueError("Invalid budget")
    row=await async_typed_projection_apply(payload,contract,actor=actor,authorize=authorize)
    raw=json.dumps(row,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
    if len(raw)>maximum:raise ValueError("Projection exceeds budget")
    return raw
