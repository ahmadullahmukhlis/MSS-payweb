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

