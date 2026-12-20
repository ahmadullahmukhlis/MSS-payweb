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
