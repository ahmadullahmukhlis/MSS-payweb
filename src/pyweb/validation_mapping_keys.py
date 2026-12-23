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

def alias_schema(fields,aliases):
    r,_=key_schema(fields)
    if not isinstance(aliases,Mapping) or len(aliases)>1000 or any(not isinstance(k,str) or not k or k in r or not isinstance(v,str) or v not in r for k,v in aliases.items()):raise ValueError('Invalid field aliases')
    return dict(aliases)

def normalize_aliases(value,fields,aliases):
    r,_=key_schema(fields);aliases=alias_schema(r,aliases)
    if not isinstance(value,Mapping) or len(value)>1000:raise ValueError('Invalid mapping')
    result={}
    for key,val in value.items():
        if not isinstance(key,str):raise ValueError('Invalid field')
        target=aliases.get(key,key)
        if target not in r or target in result:raise ValueError('Unknown or ambiguous field')
        result[target]=val
    return result

def typed_field_schema(rules):
    if not isinstance(rules,Mapping) or len(rules)>1000 or any(not isinstance(k,str) or not k or t not in (str,int,float,bool,list,dict,type(None)) for k,t in rules.items()):raise ValueError('Invalid typed schema')
    return dict(rules)

def typed_field_errors(value,rules):
    rules=typed_field_schema(rules)
    if not isinstance(value,Mapping):raise ValueError('Invalid document')
    return {k:'invalid-type' for k,t in rules.items() if k in value and type(value[k]) is not t}

def normalize_typed_document(value,*,required,optional=(),aliases=None,types=None,defaults=None):
    r,o=key_schema(required,optional);fields=r|o;aliases={} if aliases is None else aliases;types={} if types is None else typed_field_schema(types);defaults={} if defaults is None else defaults
    if not types.keys()<=fields or not isinstance(defaults,Mapping) or not defaults.keys()<=o:raise ValueError('Invalid typed schema')
    row=normalize_aliases(value,fields,aliases);row=require_keys({**defaults,**row},required=r,optional=o)
    if typed_field_errors(row,types):raise ValueError('Invalid field type')
    from copy import deepcopy
    return deepcopy(row)

def normalize_typed_batch(documents,*,maximum=100,**schema):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(documents,(tuple,list)) or len(documents)>maximum:raise ValueError('Invalid document batch')
    return tuple(normalize_typed_document(v,**schema) for v in documents)

def rename_document_fields(value,renames):
    if not isinstance(value,Mapping) or not isinstance(renames,Mapping) or not renames.keys()<=value.keys() or any(not isinstance(k,str) or not isinstance(v,str) or not v for k,v in renames.items()):raise ValueError('Invalid rename')
    result={}
    for k,v in value.items():
        target=renames.get(k,k)
        if target in result:raise ValueError('Rename collision')
        result[target]=v
    return result

def require_field_values(value,choices):
    if not isinstance(value,Mapping) or not isinstance(choices,Mapping) or len(choices)>1000:raise ValueError('Invalid choices')
    for k,allowed in choices.items():
        if not isinstance(allowed,(list,tuple)) or not 1<=len(allowed)<=1000:raise ValueError('Invalid choice inventory')
        if k not in value or not any(type(value[k]) is type(v) and value[k]==v for v in allowed):raise ValueError('Field choice denied')
    return dict(value)

def normalize_authorized_document(value,*,actor,authorize,**schema):
    from .orm_tools import sync_call
    row=normalize_typed_document(value,**schema)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in row):raise PermissionError('Field denied')
    return row

def normalize_patch_document(value,*,fields,aliases=None,types=None):
    fields,_=key_schema(fields);types={} if types is None else typed_field_schema(types)
    if not types.keys()<=fields:raise ValueError('Invalid patch schema')
    row=normalize_aliases(value,fields,{} if aliases is None else aliases)
    if not row or typed_field_errors(row,types):raise ValueError('Invalid patch')
    from copy import deepcopy
    return deepcopy(row)
