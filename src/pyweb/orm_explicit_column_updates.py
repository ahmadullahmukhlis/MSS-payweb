from sqlalchemy import inspect
from itertools import islice

def apply_patch(instance,values,*,allowed,nullable=(),immutable=()):
    if not isinstance(values,dict):raise TypeError("Expected mapping")
    if len(values)>1000:raise ValueError("Too many patch fields")
    mapper=inspect(type(instance))
    columns={p.key:p.columns for p in mapper.column_attrs}
    def fields(items):
        if isinstance(items,(str,bytes)):raise ValueError("Expected field inventory")
        raw=tuple(islice(items,1001))
        if len(raw)>1000 or any(not isinstance(n,str) or not n for n in raw):raise ValueError("Invalid field inventory")
        return set(raw)
    permitted,nullable,immutable=fields(allowed),fields(nullable),fields(immutable)
    if not permitted<=columns.keys() or not nullable<=permitted or not immutable<=columns.keys():raise ValueError("Invalid patch policy")
    if set(values)-permitted or set(values)&immutable:raise ValueError("Unapproved fields")
    for name,value in values.items():
        mapped=columns.get(name,())
        if len(mapped)!=1 or mapped[0].primary_key:raise ValueError("Field is not patchable")
        if value is None and (name not in nullable or not mapped[0].nullable):raise ValueError("Field cannot be cleared")
    for name,value in values.items():setattr(instance,name,value)
    return instance

def patchable_columns(instance):
    return tuple(p.key for p in inspect(type(instance)).column_attrs if len(p.columns)==1 and not p.columns[0].primary_key)

def patch_contract(instance,allowed,*,nullable=(),immutable=()):
    columns={p.key:p.columns[0] for p in inspect(type(instance)).column_attrs if len(p.columns)==1 and not p.columns[0].primary_key}
    rows=[]
    for values in (allowed,nullable,immutable):
        if isinstance(values,(str,bytes)): raise ValueError("Invalid field inventory")
        values=tuple(islice(values,1001))
        if len(values)>1000 or any(not isinstance(k,str) or not k for k in values) or len(set(values))!=len(values): raise ValueError("Invalid field inventory")
        rows.append(frozenset(values))
    allowed,nullable,immutable=rows
    if not allowed<=columns.keys() or not nullable<=allowed or not immutable<=columns.keys() or any(not columns[k].nullable for k in nullable): raise ValueError("Invalid field policy")
    return {"allowed":allowed,"nullable":nullable,"immutable":immutable}

def prepare_patch(instance,values,*,allowed,nullable=(),immutable=()):
    from copy import deepcopy
    policy=patch_contract(instance,allowed,nullable=nullable,immutable=immutable)
    if not isinstance(values,dict) or len(values)>1000 or not values.keys()<=policy["allowed"] or values.keys()&policy["immutable"] or any(v is None and k not in policy["nullable"] for k,v in values.items()): raise ValueError("Invalid patch")
    return deepcopy(values)

def patch_changes(instance,values,**policy):
    from copy import deepcopy
    rows=prepare_patch(instance,values,**policy)
    return {k:{"before":deepcopy(getattr(instance,k)),"after":v} for k,v in rows.items() if getattr(instance,k)!=v}

def patch_if_changed(instance,values,**policy):
    changes=patch_changes(instance,values,**policy)
    if changes: apply_patch(instance,{k:r["after"] for k,r in changes.items()},**policy)
    return tuple(changes)

def patch_require_original(instance,expected):
    if not isinstance(expected,dict) or not expected or not expected.keys()<=set(patchable_columns(instance)): raise ValueError("Invalid expected fields")
    if any(getattr(instance,k)!=v for k,v in expected.items()): raise ValueError("Patch precondition failed")
    return instance

def patch_conditional(instance,values,expected,**policy):
    patch_require_original(instance,expected)
    return patch_if_changed(instance,values,**policy)

def patch_authorized(instance,values,*,actor,authorize,**policy):
    from .orm_tools import sync_call
    from copy import deepcopy
    rows=prepare_patch(instance,values,**policy)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,deepcopy(v)) is not True for k,v in rows.items()): raise PermissionError("Patch denied")
    return apply_patch(instance,rows,**policy)

def patch_transform(instance,values,transforms,**policy):
    from .orm_tools import sync_call
    rows=prepare_patch(instance,values,**policy)
    if not isinstance(transforms,dict) or not transforms.keys()<=rows.keys() or any(not callable(v) for v in transforms.values()): raise ValueError("Invalid transforms")
    return prepare_patch(instance,{k:sync_call(transforms[k],v) if k in transforms else v for k,v in rows.items()},**policy)

def patch_validate_batch(entries,**policy):
    def freeze(items):
        if isinstance(items,(str,bytes)):raise ValueError("Expected field inventory")
        fields=tuple(islice(items,1001))
        if len(fields)>1000:raise ValueError("Invalid field inventory")
        return fields
    policy={key:freeze(value) for key,value in policy.items()}
    rows=tuple(islice(entries,101))
    if len(rows)>100: raise ValueError("Batch budget exceeded")
    return tuple((instance,prepare_patch(instance,values,**policy)) for instance,values in rows)


async def patch_async_authorized(instance,values,*,actor,authorize,**policy):
    """Preflight all field permissions before changing the mapped instance."""
    from copy import deepcopy
    from inspect import isawaitable
    rows=prepare_patch(instance,values,**policy)
    if actor is None or not callable(authorize):
        raise PermissionError("Patch denied")
    for key,value in rows.items():
        decision=authorize(actor,key,deepcopy(value))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Patch denied")
    return apply_patch(instance,rows,**policy)
