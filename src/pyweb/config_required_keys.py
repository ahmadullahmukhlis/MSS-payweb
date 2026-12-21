from collections.abc import Mapping

def required_keys(values, keys, *, reject_blank=True):
    if not isinstance(values,Mapping) or isinstance(keys,(str,bytes)):
        raise TypeError("Expected mapping and key collection")
    from itertools import islice
    if type(reject_blank) is not bool:raise ValueError('Invalid blank policy')
    keys=tuple(islice(keys,1001))
    if len(keys)>1000:raise ValueError('Too many configuration keys')
    if any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("Invalid configuration key")
    missing=tuple(dict.fromkeys(k for k in keys if k not in values or values[k] is None or (reject_blank and isinstance(values[k],str) and not values[k].strip())))
    if missing:
        raise ValueError("Missing configuration keys: "+", ".join(missing))
    return {k:values[k] for k in keys}


def validate_schema(schema):
    if not isinstance(schema,Mapping) or len(schema)>1000 or any(not isinstance(k,str) or not k or not callable(v) for k,v in schema.items()): raise ValueError('Invalid configuration schema')
    return dict(schema)


def typed_config(values,schema,*,reject_unknown=False):
    schema=validate_schema(schema)
    if type(reject_unknown) is not bool: raise ValueError('Invalid unknown policy')
    rows=required_keys(values,schema)
    if reject_unknown and not values.keys()<=schema.keys(): raise ValueError('Unknown configuration key')
    from .orm_tools import sync_call
    return {k:sync_call(cast,rows[k]) for k,cast in schema.items()}


def config_with_defaults(values,defaults,schema):
    if not isinstance(values,Mapping) or not isinstance(defaults,Mapping): raise TypeError('Expected configuration mappings')
    schema=validate_schema(schema)
    if not defaults.keys()<=schema.keys(): raise ValueError('Unknown default key')
    return typed_config({**defaults,**values},schema)


def config_missing(values,keys,*,reject_blank=True):
    from itertools import islice
    if not isinstance(values,Mapping) or isinstance(keys,(str,bytes)) or type(reject_blank) is not bool: raise ValueError('Invalid configuration policy')
    rows=tuple(islice(keys,1001))
    if len(rows)>1000 or any(not isinstance(k,str) or not k for k in rows): raise ValueError('Invalid keys')
    return tuple(dict.fromkeys(k for k in rows if k not in values or values[k] is None or reject_blank and isinstance(values[k],str) and not values[k].strip()))


def config_unknown(values,schema):
    schema=validate_schema(schema)
    if not isinstance(values,Mapping) or len(values)>10000 or any(not isinstance(k,str) for k in values): raise ValueError('Invalid configuration')
    return tuple(sorted(values.keys()-schema.keys()))


def config_check(values,schema):
    from .orm_tools import sync_call
    schema=validate_schema(schema);missing=set(config_missing(values,schema));errors={}
    for k,cast in schema.items():
        if k in missing: errors[k]='missing'
        else:
            try: sync_call(cast,values[k])
            except (ValueError,TypeError,OverflowError): errors[k]='invalid'
    return errors


def config_optional(values,schema):
    from .orm_tools import sync_call
    schema=validate_schema(schema)
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return {k:sync_call(cast,values[k]) for k,cast in schema.items() if k in values and values[k] is not None}


def config_namespace(values,prefix):
    if not isinstance(values,Mapping) or not isinstance(prefix,str) or not prefix or len(prefix)>100 or len(values)>10000 or any(not isinstance(k,str) for k in values): raise ValueError('Invalid namespace')
    return {k[len(prefix):]:v for k,v in values.items() if k.startswith(prefix) and len(k)>len(prefix)}


def typed_namespace(values,prefix,schema):
    return typed_config(config_namespace(values,prefix),schema)


def config_schema_report(values,schema):
    errors=config_check(values,schema)
    return {'valid':not errors,'errors':errors,'unknown':config_unknown(values,schema)}
