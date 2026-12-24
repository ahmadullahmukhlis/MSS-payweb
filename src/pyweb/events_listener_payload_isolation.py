from copy import deepcopy

def listen_isolated(events,name,listener):
    if not callable(listener):raise TypeError("Listener required")
    def receive(payload):
        return listener(deepcopy(payload))
    events.listen(name,receive)
    return receive

def validate_payload_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid payload budget")
    return max_bytes

def json_snapshot(payload,*,max_bytes=65536):
    import json
    validate_payload_budget(max_bytes)
    # JSON coercion of integer object keys can silently collapse fields.
    def check(value,depth=0):
        if depth>64:
            raise ValueError("Payload nesting exceeded")
        if isinstance(value,dict):
            for key,item in value.items():
                if not isinstance(key,str):
                    raise ValueError("Expected string payload keys")
                check(item,depth+1)
        elif isinstance(value,(list,tuple)):
            for item in value:
                check(item,depth+1)
    check(payload)
    encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
    raw=bytearray()
    for part in encoder.iterencode(payload):
        if len(part)>max_bytes-len(raw):
            raise ValueError("Payload exceeds budget")
        encoded=part.encode("utf-8")
        if len(encoded)>max_bytes-len(raw):
            raise ValueError("Payload exceeds budget")
        raw.extend(encoded)
    return json.loads(raw)

def payload_bytes(payload):
    import json
    return len(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))

def isolated_callback(listener,*,copier=deepcopy):
    if not callable(listener) or not callable(copier):raise TypeError("Callbacks required")
    def receive(payload):return listener(copier(payload))
    return receive

def json_isolated_callback(listener,*,max_bytes=65536):
    validate_payload_budget(max_bytes)
    return isolated_callback(listener,copier=lambda p:json_snapshot(p,max_bytes=max_bytes))

def listen_json_isolated(events,name,listener,*,max_bytes=65536):
    receive=json_isolated_callback(listener,max_bytes=max_bytes)
    events.listen(name,receive)
    return receive

def async_isolated_callback(listener,*,copier=deepcopy):
    import inspect
    if not callable(listener) or not callable(copier):raise TypeError("Callbacks required")
    async def receive(payload):
        value=listener(copier(payload))
        return await value if inspect.isawaitable(value) else value
    return receive

def listen_async_isolated(events,name,listener,*,max_bytes=65536):
    validate_payload_budget(max_bytes)
    receive=async_isolated_callback(listener,copier=lambda p:json_snapshot(p,max_bytes=max_bytes))
    events.listen(name,receive)
    return receive

def project_payload(payload,fields):
    if not isinstance(payload,dict) or not isinstance(fields,(list,tuple)) or len(fields)>100 or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields) or not set(fields)<=payload.keys():raise ValueError("Invalid payload projection")
    return {k:payload[k] for k in fields}

def listen_projected(events,name,listener,fields,*,max_bytes=65536):
    if not isinstance(fields,(list,tuple)):raise ValueError("Expected fields")
    fields=tuple(fields);validate_payload_budget(max_bytes)
    receive=isolated_callback(listener,copier=lambda p:json_snapshot(project_payload(p,fields),max_bytes=max_bytes))
    events.listen(name,receive)
    return receive

def payload_field_contract(payload,*,required=(),allowed=(),max_bytes=65536):
    if not isinstance(payload,dict) or not isinstance(required,(tuple,list)) or not isinstance(allowed,(tuple,list)) or len(allowed)>100 or any(not isinstance(k,str) or not k for k in (*required,*allowed)) or not set(required)<=set(allowed): raise ValueError("Invalid payload contract")
    if not set(required)<=payload.keys() or not payload.keys()<=set(allowed): raise ValueError("Unexpected payload fields")
    return json_snapshot(payload,max_bytes=max_bytes)

def payload_defaults(payload,defaults,*,allowed,required=()):
    if not isinstance(payload,dict) or not isinstance(defaults,dict): raise ValueError("Expected mappings")
    return payload_field_contract({**defaults,**payload},required=required,allowed=allowed)

def payload_redact(payload,fields):
    if not isinstance(payload,dict) or not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(k,str) for k in fields): raise ValueError("Invalid redaction")
    return json_snapshot({k:"[REDACTED]" if k in fields else v for k,v in payload.items()})

def payload_validate_types(payload,types):
    if not isinstance(payload,dict) or not isinstance(types,dict) or len(types)>100 or any(not isinstance(t,type) for t in types.values()): raise ValueError("Invalid types")
    if any(k not in payload or type(payload[k]) is not t for k,t in types.items()): raise ValueError("Invalid payload field type")
    return json_snapshot(payload)

def payload_transform(payload,transforms,*,max_bytes=65536):
    from .orm_tools import sync_call
    rows=json_snapshot(payload,max_bytes=max_bytes)
    if not isinstance(rows,dict) or not isinstance(transforms,dict) or not transforms.keys()<=rows.keys() or any(not callable(v) for v in transforms.values()): raise ValueError("Invalid transforms")
    return json_snapshot({k:sync_call(transforms[k],v) if k in transforms else v for k,v in rows.items()},max_bytes=max_bytes)

def payload_authorized_projection(payload,fields,*,actor,authorize,max_bytes=65536):
    from .orm_tools import sync_call
    rows=project_payload(payload,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows): raise PermissionError("Projection denied")
    return json_snapshot(rows,max_bytes=max_bytes)

def contract_listener(listener,*,allowed,required=(),max_bytes=65536):
    if not callable(listener): raise TypeError("Expected listener")
    allowed=tuple(allowed);required=tuple(required);validate_payload_budget(max_bytes)
    def receive(payload): return listener(payload_field_contract(payload,required=required,allowed=allowed,max_bytes=max_bytes))
    return receive

def listen_contract(events,name,listener,**policy):
    receive=contract_listener(listener,**policy);events.listen(name,receive);return receive

def conditional_isolated_callback(listener,predicate,*,max_bytes=65536):
    from .orm_tools import sync_call
    if not callable(listener) or not callable(predicate): raise TypeError("Expected callbacks")
    def receive(payload):
        row=json_snapshot(payload,max_bytes=max_bytes);decision=sync_call(predicate,json_snapshot(row,max_bytes=max_bytes))
        if type(decision) is not bool: raise TypeError("Expected boolean")
        return sync_call(listener,row) if decision else None
    return receive

def async_contract_listener(listener,*,allowed,required=(),max_bytes=65536):
    from inspect import isawaitable
    if not callable(listener): raise TypeError("Expected listener")
    allowed=tuple(allowed);required=tuple(required);validate_payload_budget(max_bytes)
    async def receive(payload):
        result=listener(payload_field_contract(payload,required=required,allowed=allowed,max_bytes=max_bytes))
        return await result if isawaitable(result) else result
    return receive
