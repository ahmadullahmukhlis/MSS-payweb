from collections.abc import Mapping
class AssignmentPolicy:
    def __init__(self,fillable,*,guarded=()):
        if isinstance(fillable,str) or isinstance(guarded,str): raise TypeError("Expected collections")
        self.fillable=frozenset(fillable)
        self.guarded=frozenset(guarded)
        if any(not isinstance(k,str) or not k.isidentifier() for k in self.fillable|self.guarded): raise ValueError("Invalid field")
    def allows(self,key):
        return key in self.fillable and key not in self.guarded
    def filter(self,values,*,strict=True):
        if not isinstance(values,Mapping): raise TypeError("Expected mapping")
        if strict and any(not self.allows(k) for k in values): raise ValueError("Unassignable attribute")
        return {k:v for k,v in values.items() if self.allows(k)}


def assignment_fields(policy):
    return tuple(sorted(policy.fillable-policy.guarded))


def assignment_rejected(policy,values):
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return tuple(k for k in values if not policy.allows(k))


def assignment_require(policy,values,required=()):
    from itertools import islice
    keys=tuple(islice(required,101))
    if len(keys)>100 or any(not policy.allows(k) for k in keys): raise ValueError('Invalid required fields')
    result=policy.filter(values)
    if not set(keys)<=result.keys(): raise ValueError('Missing required attributes')
    return result


def assignment_defaults(policy,values,defaults):
    if not isinstance(defaults,Mapping) or not isinstance(values,Mapping): raise TypeError('Expected mappings')
    return policy.filter({**defaults,**values})


def assignment_restrict(policy,fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)): raise ValueError('Expected fields')
    rows=tuple(islice(fields,101))
    if len(rows)>100 or not set(rows)<=set(assignment_fields(policy)): raise PermissionError('Assignment expansion denied')
    return AssignmentPolicy(rows,guarded=policy.guarded)


def assignment_intersect(left,right):
    return AssignmentPolicy(left.fillable&right.fillable,guarded=left.guarded|right.guarded)


def assignment_batch(policy,records,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError('Record budget exceeded')
    return tuple(policy.filter(v) for v in rows)


def assignment_changes(policy,before,after):
    a,b=map(policy.filter,(before,after))
    return {'updated':{k:v for k,v in b.items() if k not in a or v!=a[k]},'removed':tuple(k for k in a if k not in b)}


def assignment_transform(policy,values,transforms):
    from .orm_tools import sync_call
    rows=policy.filter(values)
    if not isinstance(transforms,Mapping) or not set(transforms)<=rows.keys() or any(not callable(f) for f in transforms.values()): raise ValueError('Invalid transforms')
    return {k:sync_call(transforms[k],v) if k in transforms else v for k,v in rows.items()}


def assign_model(policy,model,values):
    from sqlalchemy import inspect
    rows=policy.filter(values);mapper=inspect(type(model))
    if not set(rows)<=mapper.column_attrs.keys(): raise ValueError('Not mapped attributes')
    for k,v in rows.items(): setattr(model,k,v)
    return model
