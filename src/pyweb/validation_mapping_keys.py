from collections.abc import Mapping

def validate_keys(value, *, required=(), optional=()):
    if not isinstance(value,Mapping): return False
    required,optional=set(required),set(optional)
    if any(not isinstance(k,str) for k in required|optional): raise ValueError("Invalid schema")
    actual=set(value)
    return required<=actual and actual<=required|optional

def key_schema(required=(),optional=()):
    from itertools import islice
    sets=[]
    for group in (required,optional):
        if isinstance(group,(str,bytes)): raise ValueError('Expected key collection')
        keys=tuple(islice(group,1001))
        if len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid schema')
        sets.append(frozenset(keys))
    if sets[0]&sets[1]: raise ValueError('Overlapping schema keys')
    return tuple(sets)

def key_errors(value,*,required=(),optional=()):
    required,optional=key_schema(required,optional)
    if not isinstance(value,Mapping) or len(value)>1000 or any(not isinstance(k,str) for k in value): raise ValueError('Invalid mapping')
    actual=set(value)
    return {'missing':tuple(sorted(required-actual)),'unexpected':tuple(sorted(actual-required-optional))}

def require_keys(value,*,required=(),optional=()):
    errors=key_errors(value,required=required,optional=optional)
    if any(errors.values()): raise ValueError('Mapping schema mismatch')
    return dict(value)

def project_keys(value,*,required=(),optional=()):
    r,o=key_schema(required,optional)
    if not isinstance(value,Mapping) or not r<=value.keys(): raise ValueError('Missing required fields')
    return {k:value[k] for k in sorted(r|o) if k in value}

def default_keys(value,defaults,*,required=(),optional=()):
    if not isinstance(defaults,Mapping) or not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return require_keys({**defaults,**value},required=required,optional=optional)

def field_errors(value,rules):
    if not isinstance(value,Mapping) or not isinstance(rules,Mapping) or len(rules)>1000 or any(not isinstance(k,str) or not callable(v) for k,v in rules.items()): raise ValueError('Invalid field rules')
    return {k:'missing' if k not in value else 'invalid' for k,r in rules.items() if k not in value or r(value[k]) is not True}

def exclusive_keys(value,keys,*,required=False):
    if not isinstance(value,Mapping) or type(required) is not bool: raise ValueError('Invalid mapping policy')
    r,_=key_schema(keys);count=len(r&value.keys())
    return count==1 if required else count<=1

def dependent_keys(value,dependencies):
    if not isinstance(value,Mapping) or not isinstance(dependencies,Mapping) or len(dependencies)>1000: raise ValueError('Invalid dependency policy')
    for trigger,keys in dependencies.items():
        if not isinstance(trigger,str): raise ValueError('Invalid trigger')
        r,_=key_schema(keys)
        if trigger in value and not r<=value.keys(): return False
    return True

def non_null_keys(value,keys):
    r,_=key_schema(keys)
    return isinstance(value,Mapping) and all(k in value and value[k] is not None for k in r)

def mapping_batch(values,*,required=(),optional=()):
    if not isinstance(values,(tuple,list)) or len(values)>1000: raise ValueError('Invalid batch')
    r,o=key_schema(required,optional)
    return tuple(require_keys(v,required=r,optional=o) for v in values)

def missing_keys(value,required):
    r,_=key_schema(required)
    if not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return tuple(sorted(r-value.keys()))

def unexpected_keys(value,allowed):
    return key_errors(value,optional=allowed)['unexpected']

def present_keys(value,keys):
    r,_=key_schema(keys)
    if not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return tuple(sorted(r & value.keys()))

def null_keys(value,keys):
    r,_=key_schema(keys)
    if not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return tuple(sorted(k for k in r if k in value and value[k] is None))

def mapping_has_any(value,keys):
    r,_=key_schema(keys)
    return isinstance(value,Mapping) and bool(r & value.keys())

def mapping_has_all(value,keys):
    r,_=key_schema(keys)
    return isinstance(value,Mapping) and r<=value.keys()

def mapping_has_none(value,keys):
    r,_=key_schema(keys)
    return isinstance(value,Mapping) and not (r & value.keys())

def mapping_only(value,keys):
    r,_=key_schema(keys)
    if not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return {k:v for k,v in value.items() if k in r}

def mapping_without(value,keys):
    r,_=key_schema(keys)
    if not isinstance(value,Mapping): raise ValueError('Expected mapping')
    return {k:v for k,v in value.items() if k not in r}

def key_coverage(value,*,required=(),optional=()):
    r,o=key_schema(required,optional)
    errors=key_errors(value,required=r,optional=o)
    return {'required_present':tuple(sorted(r & value.keys())),'optional_present':tuple(sorted(o & value.keys())),**errors}
