from collections.abc import Mapping
from copy import deepcopy
from inspect import iscoroutinefunction

def apply_scopes(statement, registry, requested, *, maximum=20):
    if not isinstance(registry,Mapping) or not isinstance(requested,Mapping) or type(maximum) is not int or not 1<=maximum<=100 or len(requested)>maximum:
        raise ValueError("Invalid scope configuration")
    registry=scope_registry(registry)
    requested=deepcopy(dict(requested))
    if any(name not in registry for name in requested):
        raise ValueError("Unknown scope")
    if any(iscoroutinefunction(registry[name]) for name in requested):raise TypeError("Expected synchronous scopes")
    from sqlalchemy.sql import Select
    from .orm_tools import sync_call
    if not isinstance(statement,Select):raise TypeError('Expected Select')
    for name,value in requested.items():
        statement=sync_call(registry[name],statement,value)
        if not isinstance(statement,Select):
            raise TypeError("Scope must return a statement")
    return statement


def scope_registry(registry):
    if not isinstance(registry,Mapping) or len(registry)>100 or any(not isinstance(k,str) or not k.isidentifier() or not callable(v) for k,v in registry.items()): raise ValueError('Invalid scopes')
    return dict(registry)


def scope_defaults(registry,requested,defaults):
    rows=scope_registry(registry)
    if not isinstance(requested,Mapping) or not isinstance(defaults,Mapping) or not (requested.keys()|defaults.keys())<=rows.keys(): raise ValueError('Unknown scopes')
    return deepcopy({**defaults,**requested})


def scope_restrict(registry,names):
    rows=scope_registry(registry)
    if not isinstance(names,(list,tuple,set,frozenset)) or len(names)>100 or any(not isinstance(n,str) or n not in rows for n in names): raise ValueError('Unknown scopes')
    return {k:v for k,v in rows.items() if k in names}


def scope_compose(*registries):
    if not 1<=len(registries)<=20: raise ValueError('Invalid registry count')
    result={}
    for registry in registries:
        rows=scope_registry(registry)
        if result.keys()&rows.keys(): raise ValueError('Duplicate scope')
        result.update(rows)
    return scope_registry(result)


def scope_chain(*scopes):
    from sqlalchemy.sql import Select
    from .orm_tools import sync_call
    if not 1<=len(scopes)<=20 or any(not callable(v) for v in scopes): raise ValueError('Invalid scopes')
    if any(iscoroutinefunction(fn) for fn in scopes):raise TypeError("Expected synchronous scopes")
    def run(statement,value):
        if not isinstance(statement,Select):raise TypeError("Expected Select")
        for scope in scopes:
            statement=sync_call(scope,statement,value)
            if not isinstance(statement,Select): raise TypeError('Expected Select')
        return statement
    return run


def scope_when(predicate,scope):
    from .orm_tools import sync_call
    if not callable(predicate) or not callable(scope): raise TypeError('Expected callbacks')
    def conditional(statement,value):
        decision=sync_call(predicate,deepcopy(value))
        if type(decision) is not bool:raise TypeError("Expected boolean scope decision")
        return sync_call(scope,statement,value) if decision else statement
    return conditional


def scope_validate_values(registry,requested,rules):
    from .orm_tools import sync_call
    rows=scope_registry(registry)
    if not isinstance(requested,Mapping) or not isinstance(rules,Mapping) or not requested.keys()<=rows.keys() or any(k not in rows or not callable(v) for k,v in rules.items()): raise ValueError('Invalid scope values')
    requested=deepcopy(dict(requested));rules=dict(rules)
    if any(k in rules and sync_call(rules[k],deepcopy(v)) is not True for k,v in requested.items()):raise ValueError('Invalid scope value')
    return requested


def scope_query_checked(statement,registry,requested,rules):
    return apply_scopes(statement,registry,scope_validate_values(registry,requested,rules))


def scope_authorized(statement,registry,requested,*,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize):raise PermissionError('Scope denied')
    rows=scope_registry(registry)
    if not isinstance(requested,Mapping) or len(requested)>20 or not requested.keys()<=rows.keys():raise ValueError('Invalid scope selection')
    snapshot=deepcopy(dict(requested))
    if any(sync_call(authorize,actor,k,deepcopy(v)) is not True for k,v in snapshot.items()):raise PermissionError('Scope denied')
    return apply_scopes(statement,rows,snapshot)


def scope_changes(before,after):
    a,b=map(scope_registry,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k] is not b[k])}


async def scope_async_authorized(statement,registry,requested,*,actor,authorize):
    """Authorize the complete scope snapshot before applying any scope."""
    from inspect import isawaitable
    from copy import deepcopy
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select):raise TypeError("Expected Select")
    rows=scope_registry(registry)
    if not isinstance(requested,Mapping) or len(requested)>20 or not requested.keys()<=rows.keys():
        raise ValueError("Invalid scope selection")
    if actor is None or not callable(authorize):raise PermissionError("Scope denied")
    snapshot=deepcopy(dict(requested))
    for name,value in snapshot.items():
        decision=authorize(actor,name,deepcopy(value))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Scope denied")
    for name,value in snapshot.items():
        result=rows[name](statement,value)
        statement=await result if isawaitable(result) else result
        if not isinstance(statement,Select):raise TypeError("Scope must return a statement")
    return statement

def scope_apply_required(statement,registry,requested,*,required,actor,authorize,rules=None):
    """Apply mandatory server scopes first; callers cannot override them."""
    rows=scope_registry(registry)
    if not isinstance(required,Mapping) or not isinstance(requested,Mapping):raise ValueError("Invalid scopes")
    if set(required)&set(requested):raise PermissionError("Mandatory scope override denied")
    combined=scope_defaults(rows,requested,required)
    if len(combined)>20:raise ValueError("Too many scopes")
    if rules is not None:combined=scope_validate_values(rows,combined,rules)
    return scope_authorized(statement,rows,combined,actor=actor,authorize=authorize)
