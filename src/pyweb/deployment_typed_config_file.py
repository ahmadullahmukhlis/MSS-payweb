"""Validate bounded JSON configuration against an explicit scalar schema."""
from dataclasses import dataclass
from math import isfinite
from .deployment_config_file_size_contract import load_config
@dataclass(frozen=True)
class ConfigField:
    kind:type
    required:bool=True

def load_typed_config(path,fields,*,max_bytes=262144):
    if not isinstance(fields,dict) or not 1<=len(fields)<=128 or any(not isinstance(k,str) or not k or not isinstance(v,ConfigField) or v.kind not in (str,int,float,bool,type(None)) or type(v.required) is not bool for k,v in fields.items()):
        raise ValueError("Invalid configuration schema")
    result=load_config(path,max_bytes=max_bytes,required=tuple(k for k,v in fields.items() if v.required))
    if not result.keys()<=fields.keys(): raise ValueError("Unexpected configuration key")
    for key,value in result.items():
        if type(value) is not fields[key].kind or (type(value) is float and not isfinite(value)) or (type(value) is int and abs(value)>2**53-1):
            raise ValueError("Invalid configuration value")
    return result

def validate_fields(fields):
    if not isinstance(fields,dict) or not 1<=len(fields)<=128 or any(not isinstance(k,str) or not k or not isinstance(v,ConfigField) or v.kind not in (str,int,float,bool,type(None)) or type(v.required) is not bool for k,v in fields.items()): raise ValueError('Invalid configuration schema')
    return dict(fields)

def required_fields(fields):
    return tuple(k for k,v in validate_fields(fields).items() if v.required)

def optional_fields(fields):
    return tuple(k for k,v in validate_fields(fields).items() if not v.required)

def typed_value_valid(value,field):
    validate_fields({'value':field})
    return type(value) is field.kind and (type(value) is not float or isfinite(value)) and (type(value) is not int or abs(value)<=2**53-1)

def typed_config_report(data,fields):
    fields=validate_fields(fields)
    if not isinstance(data,dict): raise ValueError('Expected object')
    missing=tuple(k for k in required_fields(fields) if k not in data);extra=tuple(k for k in data if k not in fields);invalid=tuple(k for k in fields if k in data and not typed_value_valid(data[k],fields[k]))
    return {'missing':missing,'extra':extra,'invalid':invalid,'ready':not (missing or extra or invalid)}

def require_typed_values(data,fields):
    if not typed_config_report(data,fields)['ready']: raise ValueError('Invalid typed config')
    return dict(data)

def typed_config_defaults(data,fields,defaults):
    fields=validate_fields(fields)
    if not isinstance(defaults,dict) or not defaults.keys()<=fields.keys() or any(not typed_value_valid(v,fields[k]) for k,v in defaults.items()): raise ValueError('Invalid defaults')
    return require_typed_values({**defaults,**data},fields)

def typed_schema_changes(before,after):
    a,b=map(validate_fields,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def typed_schema_document(fields):
    return {k:{'kind':v.kind.__name__,'required':v.required} for k,v in validate_fields(fields).items()}

def typed_schema_from_document(document):
    types={t.__name__:t for t in (str,int,float,bool,type(None))}
    if not isinstance(document,dict) or any(not isinstance(v,dict) or set(v)!={'kind','required'} or v['kind'] not in types for v in document.values()): raise ValueError('Invalid schema document')
    return validate_fields({k:ConfigField(types[v['kind']],v['required']) for k,v in document.items()})
