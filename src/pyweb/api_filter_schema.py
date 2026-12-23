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

def filter_keys(schema):
    if not isinstance(schema, Mapping) or any(not isinstance(k,str) or not k or not callable(v) for k,v in schema.items()):
        raise ValueError("Invalid filter schema")
    return tuple(schema)

def unknown_filters(parameters,schema):
    filter_keys(schema)
    if not isinstance(parameters,Mapping):
        raise ValueError("Expected filter mapping")
    return tuple(k for k in parameters if k not in schema)

def missing_filters(parameters,required):
    if not isinstance(parameters,Mapping) or not isinstance(required,(list,tuple)) or len(required)>100 or any(not isinstance(k,str) or not k for k in required):
        raise ValueError("Invalid required filters")
    return tuple(k for k in dict.fromkeys(required) if k not in parameters)

def select_filter_schema(schema,fields):
    filter_keys(schema)
    if not isinstance(fields,(list,tuple)) or len(fields)>100 or any(k not in schema for k in fields):
        raise ValueError("Unknown schema fields")
    return {k:schema[k] for k in fields}

def merge_filter_schema(left,right):
    filter_keys(left)
    filter_keys(right)
    if left.keys() & right.keys():
        raise ValueError("Overlapping filter schemas")
    return {**left,**right}

def filter_defaults(parameters,schema,defaults,*,maximum=20,required=()):
    if not isinstance(parameters,Mapping) or not isinstance(defaults,Mapping):
        raise ValueError("Invalid filter mapping")
    return parse_filters({**defaults,**parameters},schema,maximum=maximum,required=required)

def filter_pairs(pairs,schema,*,maximum=20,required=()):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid filter budget")
    rows=tuple(islice(pairs,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Too many filters")
    parameters={}
    for key,value in rows:
        if not isinstance(key,str) or key in parameters:
            raise ValueError("Invalid or repeated filter")
        parameters[key]=value
    return parse_filters(parameters,schema,maximum=maximum,required=required)

def filter_schema_diff(before,after):
    a,b=filter_keys(before),filter_keys(after)
    return {"added":tuple(k for k in b if k not in before),"removed":tuple(k for k in a if k not in after),"changed":tuple(k for k in a if k in after and before[k] is not after[k])}

def filter_subset(parameters,schema,fields,*,maximum=20):
    if not isinstance(parameters,Mapping) or unknown_filters(parameters,schema):
        raise ValueError("Unknown filters")
    selected=select_filter_schema(schema,fields)
    return parse_filters({k:v for k,v in parameters.items() if k in selected},selected,maximum=maximum)

def apply_filter_predicates(records,filters,predicates,*,maximum=10000):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=100000 or not isinstance(filters,Mapping) or not isinstance(predicates,Mapping) or any(k not in predicates or not callable(predicates[k]) for k in filters):
        raise ValueError("Invalid predicate policy")
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Row budget exceeded")
    result=[]
    for row in rows:
        for key,value in filters.items():
            matched=sync_call(predicates[key],row,value)
            if type(matched) is not bool:
                raise TypeError("Expected boolean predicate")
            if not matched:
                break
        else:
            result.append(row)
    return result


def integer_filter(*, minimum=-(2**63), maximum=2**63-1):
    import re
    if type(minimum) is not int or type(maximum) is not int or minimum > maximum:
        raise ValueError("Invalid integer bounds")
    def parse(value):
        if not isinstance(value, str) or not re.fullmatch(r"[+-]?[0-9]{1,19}", value):
            raise ValueError("Expected integer")
        number = int(value)
        if not minimum <= number <= maximum:
            raise ValueError("Integer outside bounds")
        return number
    return parse


def boolean_filter():
    def parse(value):
        if value not in ("true", "false", "1", "0"):
            raise ValueError("Expected boolean")
        return value in ("true", "1")
    return parse


def choice_filter(choices):
    if not isinstance(choices, (tuple, list)) or not 1 <= len(choices) <= 100 or any(not isinstance(c, str) for c in choices):
        raise ValueError("Invalid choices")
    accepted = frozenset(choices)
    def parse(value):
        if value not in accepted:
            raise ValueError("Invalid choice")
        return value
    return parse


def text_filter(*, minimum=1, maximum=2048, strip=True):
    if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 2048 or type(strip) is not bool:
        raise ValueError("Invalid text bounds")
    def parse(value):
        if not isinstance(value, str):
            raise ValueError("Expected text")
        value = value.strip() if strip else value
        if not minimum <= len(value) <= maximum:
            raise ValueError("Invalid text length")
        return value
    return parse


def date_filter():
    from datetime import date
    def parse(value):
        result = date.fromisoformat(value)
        if result.isoformat() != value:
            raise ValueError("Expected ISO date")
        return result
    return parse


def uuid_filter():
    from uuid import UUID
    def parse(value):
        result = UUID(value)
        if str(result) != value.lower():
            raise ValueError("Expected canonical UUID")
        return result
    return parse


def decimal_filter(*, minimum=None, maximum=None):
    from decimal import Decimal
    import re
    if any(v is not None and (not isinstance(v, Decimal) or not v.is_finite()) for v in (minimum, maximum)) or (minimum is not None and maximum is not None and minimum > maximum):
        raise ValueError("Invalid decimal bounds")
    def parse(value):
        if not isinstance(value, str) or not re.fullmatch(r"[+-]?[0-9]{1,30}(?:\.[0-9]{1,18})?", value):
            raise ValueError("Expected decimal")
        result = Decimal(value)
        if (minimum is not None and result < minimum) or (maximum is not None and result > maximum):
            raise ValueError("Decimal outside bounds")
        return result
    return parse


def csv_filter(parser, *, maximum=100):
    from .orm_tools import sync_call
    if not callable(parser) or type(maximum) is not int or not 1 <= maximum <= 1000:
        raise ValueError("Invalid list policy")
    def parse(value):
        if not isinstance(value, str) or len(value) > 2048:
            raise ValueError("Invalid list filter")
        parts = value.split(",", maximum)
        if len(parts) > maximum or any(not p.strip() for p in parts):
            raise ValueError("Invalid list filter")
        return tuple(sync_call(parser, p.strip()) for p in parts)
    return parse


def range_filter(parser):
    from .orm_tools import sync_call
    if not callable(parser):
        raise TypeError("Expected parser")
    def parse(value):
        if not isinstance(value, str) or len(value) > 2048 or value.count("..") != 1:
            raise ValueError("Expected lower..upper")
        left, right = (sync_call(parser, p) for p in value.split(".."))
        if left > right:
            raise ValueError("Invalid range")
        return left, right
    return parse


def nullable_filter(parser, *, marker="null"):
    from .orm_tools import sync_call
    if not callable(parser) or not isinstance(marker, str) or not marker:
        raise ValueError("Invalid nullable policy")
    return lambda value: None if value == marker else sync_call(parser, value)
