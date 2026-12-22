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
