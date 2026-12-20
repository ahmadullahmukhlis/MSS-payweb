from collections.abc import Mapping

def parse_filters(parameters, schema, *, maximum=20, required=()):
    if not isinstance(parameters,Mapping) or not isinstance(schema,Mapping) or type(maximum) is not int or maximum<1 or len(parameters)>maximum:
        raise ValueError("Invalid filters")
    from itertools import islice
    from .orm_tools import sync_call
    if isinstance(required,(str,bytes)):raise ValueError("Invalid required filters")
    required=tuple(islice(required,maximum+1))
    if len(required)>maximum or any(not isinstance(name,str) or name not in schema for name in required):raise ValueError("Invalid required filters")
    if any(name not in parameters for name in required):raise ValueError("Missing required filter")
    result={}
    for name,value in parameters.items():
        if name not in schema or not callable(schema[name]):
            raise ValueError("Unsupported filter")
        if not isinstance(value,str) or len(value)>2048:
            raise ValueError("Invalid filter value")
        result[name]=sync_call(schema[name],value)
    return result
