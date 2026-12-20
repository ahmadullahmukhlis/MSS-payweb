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
