from fastapi import HTTPException
def field_authorized(handler,authorize):
    if not callable(handler) or not callable(authorize):raise TypeError("Callbacks required")
    def run(user,data):
        for field in sorted(data.model_fields_set):
            if authorize(user,field) is not True:raise HTTPException(403,"Field update forbidden")
        return handler(user,data)
    return run

def field_inventory(data):
    fields=getattr(data,'model_fields_set',None)
    if not isinstance(fields,(set,frozenset)) or len(fields)>1000 or any(not isinstance(v,str) or not v for v in fields):raise ValueError('Invalid field inventory')
    return tuple(sorted(fields))

def field_permission_report(user,data,authorize):
    from .orm_tools import sync_call
    if not callable(authorize):raise TypeError('Expected authorization')
    fields=field_inventory(data);allowed=[];denied=[]
    for field in fields:
        (allowed if user is not None and sync_call(authorize,user,field) is True else denied).append(field)
    return {'allowed':tuple(allowed),'denied':tuple(denied)}

def field_require_permissions(user,data,authorize):
    if user is None:raise HTTPException(401,'Authentication required')
    row=field_permission_report(user,data,authorize)
    if row['denied']:raise HTTPException(403,'Field update forbidden')
    return row['allowed']

def field_allowlist_policy(fields):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(v,str) or not v for v in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid field allowlist')
    return frozenset(fields)

def field_require_allowlist(data,fields):
    allowed=field_allowlist_policy(fields);actual=field_inventory(data)
    if not set(actual)<=allowed:raise HTTPException(403,'Field update forbidden')
    return actual

def field_checked_handler(handler,authorize,*,fields):
    from .orm_tools import sync_call
    allowed=tuple(field_allowlist_policy(fields))
    if not callable(handler) or not callable(authorize):raise TypeError('Callbacks required')
    def run(user,data):
        field_require_allowlist(data,allowed);field_require_permissions(user,data,authorize)
        return sync_call(handler,user,data)
    return run

def field_permission_matrix(user,fields,authorize):
    from .orm_tools import sync_call
    if not callable(authorize):raise TypeError('Expected authorization')
    return {v:user is not None and sync_call(authorize,user,v) is True for v in sorted(field_allowlist_policy(fields))}

def field_require_nonempty(data):
    rows=field_inventory(data)
    if not rows:raise HTTPException(422,'No fields supplied')
    return rows

def field_require_dependencies(data,dependencies):
    actual=set(field_inventory(data))
    if not isinstance(dependencies,dict) or len(dependencies)>1000:raise ValueError('Invalid dependencies')
    for k,v in dependencies.items():
        if not isinstance(k,str) or not k:raise ValueError('Invalid field')
        required=field_allowlist_policy(v)
        if k in actual and not required<=actual:raise HTTPException(422,'Required related field missing')
    return tuple(sorted(actual))

def field_guarded_update(handler,authorize,*,fields,dependencies):
    checked=field_checked_handler(handler,authorize,fields=fields)
    if not isinstance(dependencies,dict):raise ValueError('Invalid dependencies')
    policy={k:tuple(field_allowlist_policy(v)) for k,v in dependencies.items()}
    def run(user,data):
        field_require_nonempty(data);field_require_dependencies(data,policy)
        return checked(user,data)
    return run
