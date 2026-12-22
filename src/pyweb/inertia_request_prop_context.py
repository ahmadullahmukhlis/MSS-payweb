from .inertia import Inertia
class ContextInertia(Inertia):
    def render_for(self,request,component,*,principal,project,props=None,**options):
        if not callable(project):raise TypeError("Projection required")
        projected=project(principal)
        if not isinstance(projected,dict):raise TypeError("Projected identity must be a dictionary")
        combined=dict(props or {})
        if "auth" in combined:raise ValueError("Reserved auth prop")
        combined["auth"]={"user":projected}
        return self.render(request,component,combined,**options)

def validate_fields(fields):
    from .inertia import key
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=64 or any(not key(f) for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid identity fields")
    return tuple(fields)

def project_identity(principal,fields):
    from collections.abc import Mapping
    if not isinstance(principal,Mapping):
        raise TypeError("Expected principal mapping")
    fields=validate_fields(fields)
    if not set(fields)<=principal.keys():
        raise ValueError("Missing identity field")
    return {field:principal[field] for field in fields}

def identity_projector(fields):
    fields=validate_fields(fields)
    return lambda principal:project_identity(principal,fields)

def validate_identity(identity,*,max_bytes=16384):
    import json
    from .inertia import key
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or not isinstance(identity,dict) or len(identity)>64 or any(not key(k) for k in identity):
        raise ValueError("Invalid identity projection")
    if any(type(v) not in (str,int,float,bool,type(None)) for v in identity.values()):
        raise ValueError("Identity fields must be scalar")
    raw=json.dumps(identity,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:
        raise ValueError("Identity projection exceeds budget")
    return json.loads(raw)

def auth_props(principal,project,*,max_bytes=16384):
    if not callable(project):
        raise TypeError("Projection required")
    return {"auth":{"user":validate_identity(project(principal),max_bytes=max_bytes)}}

def combine_props(props,auth):
    from .inertia import key
    if props is None:
        props={}
    if not isinstance(props,dict) or "auth" in props or any(not key(k) for k in props) or not isinstance(auth,dict) or set(auth)!={"auth"}:
        raise ValueError("Invalid page props")
    return {**props,**auth}

def guest_props(props=None):
    return combine_props(props,{"auth":{"user":None}})

def render_guest(inertia,request,component,props=None,**options):
    return inertia.render(request,component,guest_props(props),**options)

def render_checked(inertia,request,component,*,principal,project,authorize,props=None,max_bytes=16384,**options):
    if principal is None or not callable(authorize) or authorize(request,principal,component) is not True:
        raise PermissionError("Page denied")
    combined=combine_props(props,auth_props(principal,project,max_bytes=max_bytes))
    return inertia.render(request,component,combined,**options)

def projection_report(principal,project,*,max_bytes=16384):
    import json
    identity=auth_props(principal,project,max_bytes=max_bytes)["auth"]["user"]
    return {"fields":tuple(sorted(identity)),"count":len(identity),"bytes":len(json.dumps(identity,ensure_ascii=False,separators=(",",":")).encode())}


def optional_identity(principal,fields):
    if principal is None: return None
    return validate_identity(project_identity(principal,fields))


def identity_with_defaults(principal,required,defaults):
    from collections.abc import Mapping
    if not isinstance(principal,Mapping) or not isinstance(defaults,dict): raise ValueError('Invalid identity')
    names=validate_fields([*required,*defaults]);result=project_identity({**defaults,**principal},names)
    return validate_identity(result)


def identity_aliases(principal,aliases):
    if not isinstance(aliases,dict): raise ValueError('Invalid aliases')
    validate_fields(list(aliases));validate_fields(list(aliases.values()))
    return validate_identity({aliases[k]:v for k,v in project_identity(principal,list(aliases)).items()})


def identity_provider(fields,lookup):
    fields=validate_fields(fields)
    if not callable(lookup): raise TypeError('Expected identity lookup')
    from .orm_tools import sync_call
    def provider(request):
        principal=sync_call(lookup,request)
        return {'auth':{'user':optional_identity(principal,fields)}}
    return provider


def identity_permissions(principal,permissions,authorize):
    from .orm_tools import sync_call
    if not isinstance(permissions,(list,tuple)) or len(permissions)>100 or any(not isinstance(p,str) or not p for p in permissions) or len(set(permissions))!=len(permissions) or not callable(authorize): raise ValueError('Invalid permissions')
    return {p:principal is not None and sync_call(authorize,principal,p) is True for p in permissions}


def permission_props(principal,permissions,authorize):
    return {'permissions':identity_permissions(principal,permissions,authorize)}


def identity_page_props(principal,fields,props=None):
    return combine_props(props,{'auth':{'user':optional_identity(principal,fields)}})


def identity_changed(previous,current,fields):
    return optional_identity(previous,fields)!=optional_identity(current,fields)


def render_identity_page(inertia,request,component,*,principal,fields,authorize,props=None,**options):
    from .orm_tools import sync_call
    if principal is None or not callable(authorize) or sync_call(authorize,request,principal,component) is not True: raise PermissionError('Page denied')
    return inertia.render(request,component,identity_page_props(principal,fields,props),**options)


def identity_scope_props(principal,fields,permissions,authorize,props=None):
    from .inertia import key
    result=identity_page_props(principal,fields,props)
    if 'permissions' in result: raise ValueError('Reserved permissions prop')
    rights=identity_permissions(principal,permissions,authorize)
    if any(not key(k) for k in rights): raise ValueError('Invalid permission prop')
    return {**result,'permissions':rights}

def identity_projection_policy(fields,*,max_bytes=16384):
    names=validate_fields(fields)
    validate_identity({},max_bytes=max_bytes)
    return {'fields':names,'max_bytes':max_bytes}

def identity_policy_project(principal,policy):
    if not isinstance(policy,dict) or set(policy)!={'fields','max_bytes'}:raise ValueError('Invalid policy')
    p=identity_projection_policy(**policy)
    if principal is None:return None
    return validate_identity(project_identity(principal,p['fields']),max_bytes=p['max_bytes'])

def identity_policy_provider(policy,lookup):
    from .orm_tools import sync_call
    p=identity_projection_policy(**policy)
    if not callable(lookup):raise TypeError('Expected lookup')
    def provider(request):return {'auth':{'user':identity_policy_project(sync_call(lookup,request),p)}}
    return provider

def identity_require_fields(identity,fields):
    row=validate_identity(identity)
    if not set(validate_fields(fields))<=row.keys():raise ValueError('Missing identity field')
    return row

def identity_require_types(identity,types):
    row=validate_identity(identity)
    if not isinstance(types,dict) or not types or any(k not in row or v not in (str,int,float,bool,type(None)) for k,v in types.items()):raise ValueError('Invalid field types')
    if any(type(row[k]) is not v for k,v in types.items()):raise ValueError('Identity type mismatch')
    return row

def identity_projection_changes(previous,current,policy):
    a=identity_policy_project(previous,policy) or {};b=identity_policy_project(current,policy) or {}
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if type(a[k]) is not type(b[k]) or a[k]!=b[k]))}

def identity_policy_props(principal,policy,props=None):
    return combine_props(props,{'auth':{'user':identity_policy_project(principal,policy)}})

def identity_policy_render(inertia,request,component,*,principal,policy,authorize,props=None,**options):
    from .orm_tools import sync_call
    if principal is None or not callable(authorize) or sync_call(authorize,request,principal,component) is not True:raise PermissionError('Page denied')
    return inertia.render(request,component,identity_policy_props(principal,policy,props),**options)

def identity_policy_fingerprint(principal,policy):
    import hashlib,json
    row=identity_policy_project(principal,policy)
    return hashlib.sha256(json.dumps(row,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def identity_policy_require_unchanged(previous,current,policy):
    if any(identity_projection_changes(previous,current,policy).values()):raise ValueError('Identity projection changed')
    return identity_policy_project(current,policy)
