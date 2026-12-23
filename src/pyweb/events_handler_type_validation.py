from pydantic import BaseModel

def listen_validated(events,name,schema,listener):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(listener):raise TypeError("Invalid listener")
    def receive(payload):
        return listener(schema.model_validate(payload))
    events.listen(name,receive)
    return receive

def validate_schema(schema):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Expected Pydantic model")
    return schema

def validate_payload(schema,payload,*,strict=True):
    if type(strict) is not bool:raise ValueError("Invalid strict policy")
    return validate_schema(schema).model_validate(payload,strict=strict)

def dump_payload(schema,payload,*,strict=True):
    return validate_payload(schema,payload,strict=strict).model_dump(mode="json")

def validate_batch(schema,payloads,*,strict=True,limit=100):
    validate_schema(schema)
    if type(limit) is not int or not 1<=limit<=1000 or not isinstance(payloads,(list,tuple)) or len(payloads)>limit:raise ValueError("Invalid event batch")
    return tuple(validate_payload(schema,p,strict=strict) for p in payloads)

def typed_callback(schema,listener,*,strict=True):
    validate_schema(schema)
    if not callable(listener):raise TypeError("Listener required")
    def receive(payload):return listener(validate_payload(schema,payload,strict=strict))
    return receive

def listen_strict(events,name,schema,listener):
    if not isinstance(name,str) or not name:raise ValueError("Invalid event name")
    receive=typed_callback(schema,listener)
    events.listen(name,receive)
    return receive

def async_typed_callback(schema,listener,*,strict=True):
    import inspect
    receive=typed_callback(schema,listener,strict=strict)
    async def wrapped(payload):
        result=receive(payload)
        return await result if inspect.isawaitable(result) else result
    return wrapped

def listen_async_validated(events,name,schema,listener,*,strict=True):
    if not isinstance(name,str) or not name:raise ValueError("Invalid event name")
    receive=async_typed_callback(schema,listener,strict=strict)
    events.listen(name,receive)
    return receive

def schema_fields(schema):
    return tuple(validate_schema(schema).model_fields)

def required_fields(schema):
    return tuple(name for name,field in validate_schema(schema).model_fields.items() if field.is_required())

def event_schema_registry(schemas):
    if not isinstance(schemas,dict) or not 1<=len(schemas)<=100 or any(not isinstance(k,str) or not k or len(k)>200 for k in schemas): raise ValueError("Invalid registry")
    return {k:validate_schema(v) for k,v in schemas.items()}

def event_schema_for(schemas,name):
    return event_schema_registry(schemas)[name]

def event_schema_merge(*registries):
    result={}
    for rows in registries:
        rows=event_schema_registry(rows)
        if result.keys()&rows.keys(): raise ValueError("Duplicate schema")
        result.update(rows)
    return event_schema_registry(result)

def event_schema_json(schemas):
    return {k:v.model_json_schema() for k,v in event_schema_registry(schemas).items()}

def event_validate_named(schemas,name,payload,*,strict=True):
    return validate_payload(event_schema_for(schemas,name),payload,strict=strict)

def event_dump_named(schemas,name,payload,*,strict=True):
    return event_validate_named(schemas,name,payload,strict=strict).model_dump(mode="json")

def event_listen_registry(bus,schemas,listeners):
    rows=event_schema_registry(schemas)
    if not isinstance(listeners,dict) or not listeners.keys()<=rows.keys() or any(not callable(v) for v in listeners.values()): raise ValueError("Invalid listeners")
    callbacks={k:typed_callback(rows[k],v) for k,v in listeners.items()}
    for k,v in callbacks.items(): bus.listen(k,v)
    return callbacks

def event_dispatch_validated(bus,schemas,name,payload):
    return bus.dispatch(name,event_dump_named(schemas,name,payload))

def event_validate_envelopes(schemas,events,*,maximum=100):
    rows=event_schema_registry(schemas)
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(events,(tuple,list)) or len(events)>maximum: raise ValueError("Invalid batch")
    result=[]
    for event in events:
        if not isinstance(event,dict) or set(event)!={"name","payload"}: raise ValueError("Invalid envelope")
        result.append({"name":event["name"],"payload":event_dump_named(rows,event["name"],event["payload"])})
    return tuple(result)

def event_dispatch_batch(bus,schemas,events,**limits):
    rows=event_validate_envelopes(schemas,events,**limits)
    return tuple(bus.dispatch(r["name"],r["payload"]) for r in rows)
