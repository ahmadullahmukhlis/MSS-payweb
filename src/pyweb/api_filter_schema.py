from collections.abc import Mapping

def parse_filters(parameters, schema, *, maximum=20):
    if not isinstance(parameters,Mapping) or not isinstance(schema,Mapping) or type(maximum) is not int or maximum<1 or len(parameters)>maximum:
        raise ValueError("Invalid filters")
    result={}
    for name,value in parameters.items():
        if name not in schema or not callable(schema[name]):
            raise ValueError("Unsupported filter")
        if not isinstance(value,str) or len(value)>2048:
            raise ValueError("Invalid filter value")
        result[name]=schema[name](value)
    return result
