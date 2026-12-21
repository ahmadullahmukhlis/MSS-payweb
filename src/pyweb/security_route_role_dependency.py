from fastapi import Depends,HTTPException
def require_role(auth,load_roles,*roles):
    required=frozenset(roles)
    if not required or not all(isinstance(r,str) and r for r in required):raise ValueError("Roles required")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            if not required.intersection(load_roles(s,user)):raise HTTPException(403,"Role required")
        return user
    return dependency


def role_inventory(roles):
    from itertools import islice
    if isinstance(roles,(str,bytes)): raise ValueError('Expected role collection')
    rows=tuple(islice(roles,257))
    if len(rows)>256 or any(not isinstance(v,str) or not 1<=len(v)<=128 or any(ord(c)<33 or ord(c)>126 for c in v) for v in rows): raise ValueError('Invalid roles')
    return frozenset(rows)


def has_roles(actual,required,*,match='all'):
    a,b=map(role_inventory,(actual,required))
    if not b or match not in ('all','any'): raise ValueError('Invalid role policy')
    return b<=a if match=='all' else bool(a&b)


def role_difference(actual,required):
    return tuple(sorted(role_inventory(required)-role_inventory(actual)))


def role_changes(previous,current):
    a,b=map(role_inventory,(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def restrict_roles(actual,allowed):
    return tuple(sorted(role_inventory(actual)&role_inventory(allowed)))


def role_decision(actual,required,*,match='all'):
    a,b=map(role_inventory,(actual,required))
    return {'allowed':has_roles(a,b,match=match),'missing':tuple(sorted(b-a))}


def require_all_roles(auth,load_roles,*roles):
    from .orm_tools import sync_call
    required=role_inventory(roles)
    if not required or not callable(load_roles): raise ValueError('Roles required')
    def dependency(user=Depends(auth.current_user)):
        try:
            with auth.db.transaction() as session: actual=role_inventory(sync_call(load_roles,session,user))
        except (ValueError,TypeError): raise HTTPException(403,'Role required',headers={'Cache-Control':'no-store'}) from None
        if not required<=actual: raise HTTPException(403,'Role required',headers={'Cache-Control':'no-store'})
        return user
    return dependency


def role_policy(required,*,match='all'):
    expected=role_inventory(required)
    if not expected or match not in ('all','any'): raise ValueError('Invalid role policy')
    return lambda roles:has_roles(roles,expected,match=match)


def role_subset(requested,allowed):
    rows=role_inventory(requested)
    if not rows<=role_inventory(allowed): raise PermissionError('Role assignment denied')
    return tuple(sorted(rows))


def role_assignment_report(actual,requested,allowed):
    a=role_inventory(actual);b=role_inventory(role_subset(requested,allowed))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'unchanged':tuple(sorted(a&b))}
