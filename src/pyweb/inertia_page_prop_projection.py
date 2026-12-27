from collections.abc import Mapping
from itertools import islice
from .inertia import key
def project_props(record,fields,*,optional=(),maximum=128):
    if not isinstance(record,Mapping): raise TypeError("Mapping required")
    if type(maximum) is not int or not 1<=maximum<=1024 or isinstance(fields,(str,bytes)) or isinstance(optional,(str,bytes)): raise ValueError("Invalid projection")
    names=tuple(islice(fields,maximum+1))
    extras=tuple(islice(optional,maximum+1))
    if len(names)+len(extras)>maximum or any(not key(n) for n in names+extras) or len(set(names+extras))!=len(names)+len(extras): raise ValueError("Invalid projection")
    return {**{name:record[name] for name in names},**{name:record[name] for name in extras if name in record}}

def validate_fields(fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError("Expected fields")
    names=tuple(islice(fields,101))
    if not 1<=len(names)<=100 or any(not key(n) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid fields")
    return names

def missing_fields(record,fields):
    if not isinstance(record,Mapping):raise TypeError("Mapping required")
    return tuple(n for n in validate_fields(fields) if n not in record)

def checked_projection(record,fields):
    names=validate_fields(fields)
    if missing_fields(record,names):raise ValueError("Missing projected fields")
    return project_props(record,names)

def optional_projection(record,fields,*,default=None):
    if not isinstance(record,Mapping):raise TypeError("Mapping required")
    return {n:record.get(n,default) for n in validate_fields(fields)}

def rename_projection(record,aliases):
    if not isinstance(aliases,dict):raise ValueError("Invalid aliases")
    validate_fields(aliases);validate_fields(aliases.values())
    return {aliases[n]:v for n,v in checked_projection(record,aliases).items()}

def project_records(records,fields,*,limit=1000):
    from itertools import islice
    names=validate_fields(fields)
    if type(limit) is not int or not 1<=limit<=10000 or isinstance(records,(str,bytes,Mapping)):raise ValueError("Invalid record limit")
    rows=tuple(islice(records,limit+1))
    if len(rows)>limit:raise ValueError("Too many records")
    return [checked_projection(row,names) for row in rows]

def projection_report(record,fields):
    names=validate_fields(fields)
    return {"fields":names,"missing":missing_fields(record,names),"excluded_count":len(record.keys()-set(names))}

def merge_projections(*projections):
    result={}
    for row in projections:
        if not isinstance(row,Mapping) or len(row)>100-len(result) or any(not key(n) for n in row) or result.keys()&row.keys():raise ValueError("Invalid projection merge")
        result.update(row)
        if len(result)>100:raise ValueError("Projection budget exceeded")
    return result

def project_groups(record,groups):
    if not isinstance(groups,dict) or not 1<=len(groups)<=32 or any(not key(g) for g in groups):raise ValueError("Invalid groups")
    prepared={g:validate_fields(names) for g,names in groups.items()}
    if sum(map(len,prepared.values()))>1024:raise ValueError("Group projection budget exceeded")
    return {g:checked_projection(record,names) for g,names in prepared.items()}

def projection_json(record,fields,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte budget")
    raw=json.dumps(checked_projection(record,fields),allow_nan=False,ensure_ascii=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Projection exceeds budget")
    return raw


def project_with_defaults(record,required,defaults,*,maximum=128):
    if not isinstance(defaults,Mapping) or type(maximum) is not int or not 1<=maximum<=1024 or len(defaults)>maximum:raise ValueError("Invalid defaults")
    from copy import deepcopy
    projected=project_props(record,required,optional=tuple(defaults),maximum=maximum)
    for name,value in defaults.items():
        if name not in projected:projected[name]=deepcopy(value)
    return projected

def projection_policy(required,optional=(),*,maximum=128):
    if type(maximum) is not int or not 1<=maximum<=1024 or isinstance(required,(str,bytes)) or isinstance(optional,(str,bytes)):raise ValueError('Invalid policy')
    a=tuple(islice(required,maximum+1));b=tuple(islice(optional,maximum+1))
    if not a or len(a)+len(b)>maximum or any(not key(v) for v in a+b) or len(set(a+b))!=len(a+b):raise ValueError('Invalid fields')
    return {'required':a,'optional':b,'maximum':maximum}

def projection_apply_policy(record,policy):
    p=projection_policy(**policy)
    return project_props(record,p['required'],optional=p['optional'],maximum=p['maximum'])

def projection_authorized(record,policy,*,actor,authorize):
    from .orm_tools import sync_call
    p=projection_policy(**policy)
    if actor is None or not callable(authorize):raise PermissionError('Projection denied')
    if any(sync_call(authorize,actor,k) is not True for k in p['required']):raise PermissionError('Required prop denied')
    allowed=tuple(k for k in p['optional'] if sync_call(authorize,actor,k) is True)
    return project_props(record,p['required'],optional=allowed,maximum=p['maximum'])

def projection_checked_values(record,policy,validators):
    from .orm_tools import sync_call
    rows=projection_apply_policy(record,policy)
    if not isinstance(validators,dict) or not validators.keys()<=rows.keys() or any(not callable(v) for v in validators.values()):raise ValueError('Invalid validators')
    if any(sync_call(v,rows[k]) is not True for k,v in validators.items()):raise ValueError('Invalid projected value')
    return rows

def projection_batch_authorized(records,policy,*,actor,authorize,limit=1000):
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError('Invalid limit')
    rows=tuple(islice(records,limit+1))
    if len(rows)>limit:raise ValueError('Too many records')
    return tuple(projection_authorized(v,policy,actor=actor,authorize=authorize) for v in rows)

def projection_policy_intersection(left,right):
    a,b=map(lambda p:projection_policy(**p),(left,right));allowed=set(b['required']+b['optional'])
    required=tuple(k for k in a['required'] if k in b['required']);optional=tuple(k for k in a['required']+a['optional'] if k in allowed and k not in required)
    return projection_policy(required,optional,maximum=min(a['maximum'],b['maximum']))

def projection_policy_restrict(before,after):
    a,b=map(lambda p:projection_policy(**p),(before,after))
    if not set(b['required']+b['optional'])<=set(a['required']+a['optional']) or b['maximum']>a['maximum']:raise ValueError('Projection expanded')
    return b

def projection_policy_report(record,policy):
    p=projection_policy(**policy)
    if not isinstance(record,Mapping):raise TypeError('Expected mapping')
    return {'missing':tuple(k for k in p['required'] if k not in record),'available':tuple(k for k in p['required']+p['optional'] if k in record),'excluded_count':len(record.keys()-set(p['required']+p['optional']))}

def projection_policy_json(record,policy,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError('Invalid budget')
    raw=json.dumps(projection_apply_policy(record,policy),allow_nan=False,ensure_ascii=False,separators=(',',':'))
    if len(raw.encode())>max_bytes:raise ValueError('Projection exceeds budget')
    return raw

def projection_policy_resolver(policy):
    p=projection_policy(**policy)
    return lambda record:projection_apply_policy(record,p)
