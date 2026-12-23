import re

def env_key(key,prefix=''):
    if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*',key): raise ValueError('Invalid config key')
    return prefix+key.replace('.','__').upper()


def env_lookup(env,key,default=None,prefix=''):
    return env.get(env_key(key,prefix),default)


def env_present(env,key,prefix=''):
    return env_key(key,prefix) in env


def env_required(env,key,prefix=''):
    return env[env_key(key,prefix)]


def env_boolean(value):
    v=value.strip().lower()
    if v in {'1','true','yes','on'}: return True
    if v in {'0','false','no','off'}: return False
    raise ValueError('Invalid boolean')


def env_integer(value):
    if not re.fullmatch(r'[+-]?[0-9]+',value): raise ValueError('Invalid integer')
    return int(value)


def env_list(value):
    return [item.strip() for item in value.split(',') if item.strip()]


def env_overlay(defaults,env,prefix=''):
    return {k:env_lookup(env,k,v,prefix) for k,v in defaults.items()}


def env_missing(env,keys,prefix=''):
    return [k for k in keys if not env_present(env,k,prefix)]


def env_typed(env,converters,prefix=''):
    return {k:convert(env_required(env,k,prefix)) for k,convert in converters.items()}

def env_decimal(value):
    from decimal import Decimal
    if not isinstance(value,str) or not re.fullmatch(r"[+-]?[0-9]{1,30}(?:\.[0-9]{1,18})?",value): raise ValueError("Invalid decimal")
    return Decimal(value)

def env_choice(value,choices):
    if not isinstance(choices,(list,tuple)) or not choices or value not in choices: raise ValueError("Invalid choice")
    return value

def env_json(value,*,maximum=65536):
    from .json_serialization import strict_loads
    if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError("Invalid JSON budget")
    return strict_loads(value,max_bytes=maximum)

def env_integer_range(value,minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum or not isinstance(value,str) or len(value)>20: raise ValueError("Invalid integer bounds")
    result=env_integer(value)
    if not minimum<=result<=maximum: raise ValueError("Integer outside bounds")
    return result

def env_nonblank(value,*,maximum=4096):
    if type(maximum) is not int or maximum<1 or not isinstance(value,str) or not value.strip() or len(value)>maximum: raise ValueError("Invalid text")
    return value

def env_key_map(keys,prefix=''):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or not isinstance(prefix,str) or prefix and not re.fullmatch(r"[A-Z_][A-Z0-9_]*",prefix): raise ValueError("Invalid key inventory")
    result={k:env_key(k,prefix) for k in keys}
    if len(result)!=len(keys) or len(set(result.values()))!=len(result): raise ValueError("Environment key collision")
    return result

def env_unknown(env,keys,prefix):
    if not prefix: raise ValueError("Explicit prefix required")
    allowed=set(env_key_map(keys,prefix).values())
    return tuple(sorted(k for k in env if k.startswith(prefix) and k not in allowed))

def env_typed_defaults(env,defaults,converters,*,prefix=''):
    from .orm_tools import sync_call
    if not isinstance(defaults,dict) or not isinstance(converters,dict) or not converters.keys()<=defaults.keys() or any(not callable(c) for c in converters.values()): raise ValueError("Invalid converter mapping")
    keys=env_key_map(list(defaults),prefix)
    return {k:sync_call(converters[k],env[keys[k]]) if k in converters and keys[k] in env else env.get(keys[k],v) for k,v in defaults.items()}

def env_source_report(env,keys,prefix=''):
    return {k:"environment" if v in env else "default" for k,v in env_key_map(keys,prefix).items()}

def env_require_known(env,keys,prefix):
    unknown=env_unknown(env,keys,prefix)
    if unknown: raise ValueError("Unexpected environment keys")
    return env_source_report(env,keys,prefix)
