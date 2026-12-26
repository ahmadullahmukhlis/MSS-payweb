from pydantic import BaseModel

def validated_handler(schema,handler,*,strict=None,with_context=False):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or not callable(handler) or (strict is not None and type(strict) is not bool) or type(with_context) is not bool:
        raise TypeError("Invalid handler configuration")
    if with_context:
        def run(payload,context):
            return handler(schema.model_validate(payload,strict=strict),context)
    else:
        def run(payload):
            return handler(schema.model_validate(payload,strict=strict))
    return run

def validate_schema(schema):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Expected Pydantic model")
    return schema

def parse_job(schema,payload,*,strict=True):
    if type(strict) is not bool or not isinstance(payload,dict):raise ValueError("Invalid job payload")
    return validate_schema(schema).model_validate(payload,strict=strict)

def serialize_job(schema,payload,*,strict=True):
    return parse_job(schema,payload,strict=strict).model_dump(mode="json")

def schema_fields(schema):
    return tuple(validate_schema(schema).model_fields)

def required_fields(schema):
    return tuple(k for k,f in validate_schema(schema).model_fields.items() if f.is_required())

def strict_handler(schema,handler):
    validate_schema(schema)
    if not callable(handler):raise TypeError("Handler required")
    return lambda payload:handler(parse_job(schema,payload))

def validate_batch(schema,payloads,*,max_jobs=100):
    from itertools import islice
    validate_schema(schema)
    if type(max_jobs) is not int or not 1<=max_jobs<=1000:raise ValueError("Invalid job limit")
    rows=tuple(islice(payloads,max_jobs+1))
    if len(rows)>max_jobs:raise ValueError("Too many jobs")
    return tuple(serialize_job(schema,p) for p in rows)

def schema_report(schema):
    return {"fields":schema_fields(schema),"required":required_fields(schema)}

def dispatch_typed(queue,name,schema,payload,*,session=None,delay=0):
    if type(delay) is not int or delay<0:raise ValueError("Invalid delay")
    return queue.dispatch(name,serialize_job(schema,payload),session=session,delay=delay)

def register_typed(queue,name,schema,handler):
    if not isinstance(name,str) or not name:raise ValueError("Invalid handler name")
    callback=strict_handler(schema,handler);queue.register(name,callback)
    return callback

def schema_optional_fields(schema):
    required=set(required_fields(schema))
    return tuple(k for k in schema_fields(schema) if k not in required)

def schema_unknown_fields(schema,payload):
    if not isinstance(payload,dict): raise ValueError("Invalid payload")
    fields=set(schema_fields(schema))
    return tuple(k for k in payload if k not in fields)

def parse_job_exact(schema,payload):
    if schema_unknown_fields(schema,payload): raise ValueError("Unknown job fields")
    return parse_job(schema,payload)

def schema_registry(schemas):
    if not isinstance(schemas,dict) or not 1<=len(schemas)<=100 or any(not isinstance(k,str) or not k for k in schemas): raise ValueError("Invalid registry")
    return {k:validate_schema(v) for k,v in schemas.items()}

def schema_registry_report(schemas):
    return {k:schema_report(v) for k,v in schema_registry(schemas).items()}

def typed_job_document(name,payload,schemas):
    schemas=schema_registry(schemas)
    if name not in schemas: raise ValueError("Unknown job")
    return {"name":name,"payload":parse_job_exact(schemas[name],payload).model_dump(mode="json")}

def typed_job_batch(jobs,schemas,*,maximum=100):
    from itertools import islice
    schemas=schema_registry(schemas)
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch limit")
    rows=tuple(islice(jobs,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,dict) or set(v)!={"name","payload"} for v in rows): raise ValueError("Invalid job batch")
    return tuple(typed_job_document(v["name"],v["payload"],schemas) for v in rows)

def dispatch_typed_batch(queue,jobs,schemas,*,session,delay=0,maximum=100):
    if session is None or type(delay) is not int or delay<0: raise ValueError("Transaction session required")
    rows=typed_job_batch(jobs,schemas,maximum=maximum)
    return tuple(queue.dispatch(v["name"],v["payload"],session=session,delay=delay) for v in rows)

def exact_handler(schema,handler):
    validate_schema(schema)
    if not callable(handler): raise TypeError("Expected handler")
    return lambda payload:handler(parse_job_exact(schema,payload))

def register_exact_handlers(queue,schemas,handlers):
    schemas=schema_registry(schemas)
    if not isinstance(handlers,dict) or handlers.keys()!=schemas.keys() or any(not callable(v) for v in handlers.values()): raise ValueError("Invalid handler registry")
    callbacks={k:exact_handler(schema,handlers[k]) for k,schema in schemas.items()}
    for k,callback in callbacks.items(): queue.register(k,callback)
    return callbacks


def async_exact_handler(schema,handler,*,with_context=False):
    """Preserve strict payload validation for asynchronous worker callbacks."""
    from inspect import isawaitable
    validate_schema(schema)
    if not callable(handler) or type(with_context) is not bool:
        raise ValueError("Invalid handler configuration")
    async def invoke(payload,*args):
        parsed=parse_job_exact(schema,payload)
        value=handler(parsed,*args)
        return await value if isawaitable(value) else value
    if with_context:
        async def run(payload,context):return await invoke(payload,context)
    else:
        async def run(payload):return await invoke(payload)
    return run


def register_async_exact_handlers(queue,schemas,handlers,*,context_jobs=()):
    schemas=schema_registry(schemas)
    if not isinstance(handlers,dict) or handlers.keys()!=schemas.keys() or any(not callable(v) for v in handlers.values()):
        raise ValueError("Invalid handler registry")
    if not isinstance(context_jobs,(tuple,list)) or len(context_jobs)>100 or len(set(context_jobs))!=len(context_jobs) or not set(context_jobs)<=schemas.keys():
        raise ValueError("Invalid context jobs")
    callbacks={key:async_exact_handler(schema,handlers[key],with_context=key in context_jobs) for key,schema in schemas.items()}
    for key,callback in callbacks.items():
        queue.register(key,callback,**({"with_context":True} if key in context_jobs else {}))
    return callbacks
