from fastapi import Depends,HTTPException
from itertools import islice

def _scopes(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected scope collection")
    raw=tuple(islice(values,257))
    if len(raw)>256 or any(not isinstance(x,str) or not 1<=len(x)<=256 or any(ord(c)<33 or ord(c)>126 for c in x) for x in raw):raise ValueError("Invalid scope inventory")
    return frozenset(raw)

def require_scopes(auth,load_scopes,*required):
    expected=_scopes(required)
    if not expected or not callable(load_scopes):raise ValueError("Scopes required")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            try:actual=_scopes(load_scopes(s,user))
            except (TypeError,ValueError):raise HTTPException(403,"Insufficient permissions") from None
            if not expected<=actual:raise HTTPException(403,"Insufficient permissions")
        return user
    return dependency


def scope_inventory(values):
    return tuple(sorted(_scopes(values)))


def missing_scopes(actual,required):
    return tuple(sorted(_scopes(required)-_scopes(actual)))


def has_all_scopes(actual,required):
    expected=_scopes(required)
    if not expected: raise ValueError('Scopes required')
    return expected<=_scopes(actual)


def has_any_scope(actual,required):
    expected=_scopes(required)
    if not expected: raise ValueError('Scopes required')
    return bool(expected&_scopes(actual))


def scope_intersection(left,right):
    return tuple(sorted(_scopes(left)&_scopes(right)))


def scope_changes(previous,current):
    a,b=map(_scopes,(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def restrict_scopes(actual,allowed):
    return tuple(sorted(_scopes(actual)&_scopes(allowed)))


def require_scope_subset(requested,allowed):
    rows=_scopes(requested)
    if not rows<=_scopes(allowed): raise PermissionError('Insufficient permissions')
    return tuple(sorted(rows))


def scope_decision(actual,required,*,match='all'):
    if match not in ('all','any'): raise ValueError('Invalid scope match')
    expected=_scopes(required);granted=_scopes(actual)
    if not expected: raise ValueError('Scopes required')
    return {'allowed':expected<=granted if match=='all' else bool(expected&granted),'missing':tuple(sorted(expected-granted))}


def require_any_scope(auth,load_scopes,*required):
    from .orm_tools import sync_call
    expected=_scopes(required)
    if not expected or not callable(load_scopes): raise ValueError('Scopes required')
    def dependency(user=Depends(auth.current_user)):
        try:
            with auth.db.transaction() as session: actual=_scopes(sync_call(load_scopes,session,user))
        except (ValueError,TypeError): raise HTTPException(403,'Insufficient permissions',headers={'Cache-Control':'no-store'}) from None
        if not actual&expected: raise HTTPException(403,'Insufficient permissions',headers={'Cache-Control':'no-store'})
        return user
    return dependency
