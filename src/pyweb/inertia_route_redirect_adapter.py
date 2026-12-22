from .inertia import local_url
def redirect_named(inertia,request,name,**parameters):
    target=request.app.url_path_for(name,**parameters)
    return inertia.redirect(request,local_url(str(target)))

def validate_route_name(name):
    if not isinstance(name,str) or not 1<=len(name)<=200 or any(ord(c)<33 or ord(c)>126 for c in name):
        raise ValueError("Invalid route name")
    return name

def validate_parameters(parameters):
    if not isinstance(parameters,dict) or len(parameters)>32:
        raise ValueError("Invalid route parameters")
    for name,value in parameters.items():
        if not isinstance(name,str) or not name.isidentifier() or type(value) not in (str,int):
            raise ValueError("Invalid route parameter")
        v=str(value)
        if not 1<=len(v)<=512 or v in (".","..") or any(c in v for c in ("/","\\","?","#","%")) or any(ord(c)<32 or ord(c)==127 for c in v):
            raise ValueError("Invalid route segment")
    return dict(parameters)

def named_target(request,name,parameters=None):
    from urllib.parse import urlsplit,unquote
    target=str(request.app.url_path_for(validate_route_name(name),**validate_parameters({} if parameters is None else parameters)))
    parsed=urlsplit(target)
    if parsed.query or parsed.fragment or any(p in (".","..") for p in unquote(parsed.path).split("/")):
        raise ValueError("Invalid route target")
    return local_url(target)

def query_pairs(query):
    if not isinstance(query,(list,tuple)) or len(query)>100:
        raise ValueError("Invalid query")
    pairs=[]
    for name,value in query:
        if not isinstance(name,str) or not 1<=len(name)<=128 or type(value) not in (str,int) or len(str(value))>1024 or any(ord(c)<32 or ord(c)==127 for c in name+str(value)):
            raise ValueError("Invalid query parameter")
        pairs.append((name,str(value)))
    return tuple(pairs)

def target_with_query(target,query):
    from urllib.parse import urlencode,urlsplit
    target=local_url(target)
    parsed=urlsplit(target)
    if parsed.query or parsed.fragment:
        raise ValueError("Expected path without query or fragment")
    encoded=urlencode(query_pairs(query))
    return local_url(target+("?" + encoded if encoded else ""))

def named_query_target(request,name,parameters=None,*,query=()):
    return target_with_query(named_target(request,name,parameters),query)

def redirect_checked(inertia,request,name,parameters=None,*,query=()):
    return inertia.redirect(request,named_query_target(request,name,parameters,query=query))

def location_named(inertia,request,name,parameters=None,*,query=()):
    return inertia.location(request,named_query_target(request,name,parameters,query=query))

def redirect_allowed(inertia,request,name,parameters=None,*,allowed,query=()):
    if not isinstance(allowed,(tuple,list,set,frozenset)) or len(allowed)>100 or any(not isinstance(n,str) for n in allowed) or name not in allowed:
        raise PermissionError("Route not allowed")
    return redirect_checked(inertia,request,name,parameters,query=query)

def redirect_report(response):
    if response.status_code==409:
        header="x-inertia-location"
    elif response.status_code in (301,302,303,307,308):
        header="location"
    else:
        raise ValueError("Expected redirect response")
    return {"status":response.status_code,"target":local_url(response.headers[header]),"protocol":header}

def redirect_policy(routes):
    if not isinstance(routes,dict) or not 1<=len(routes)<=100:raise ValueError('Invalid route policy')
    result={}
    for name,row in routes.items():
        validate_route_name(name)
        if not isinstance(row,dict) or set(row)!={'parameters','query'}:raise ValueError('Invalid route rule')
        for field in ('parameters','query'):
            keys=row[field]
            if not isinstance(keys,(tuple,list)) or len(keys)>32 or any(not isinstance(k,str) or not k.isidentifier() for k in keys) or len(keys)!=len(set(keys)):raise ValueError('Invalid route fields')
        result[name]={'parameters':tuple(row['parameters']),'query':tuple(row['query'])}
    return result

def redirect_policy_rule(policy,name):
    rows=redirect_policy(policy)
    if name not in rows:raise PermissionError('Route not allowed')
    return rows[name]

def redirect_policy_arguments(policy,name,parameters=None,query=()):
    rule=redirect_policy_rule(policy,name)
    p=validate_parameters({} if parameters is None else parameters);q=query_pairs(query)
    if set(p)!=set(rule['parameters']) or not {k for k,v in q}<=set(rule['query']) or len({k for k,v in q})!=len(q):raise PermissionError('Route arguments denied')
    return p,q

def redirect_policy_target(request,policy,name,parameters=None,*,query=()):
    p,q=redirect_policy_arguments(policy,name,parameters,query)
    return named_query_target(request,name,p,query=q)

def redirect_policy_redirect(inertia,request,policy,name,parameters=None,*,query=()):
    return inertia.redirect(request,redirect_policy_target(request,policy,name,parameters,query=query))

def redirect_policy_location(inertia,request,policy,name,parameters=None,*,query=()):
    return inertia.location(request,redirect_policy_target(request,policy,name,parameters,query=query))

def redirect_policy_authorized(inertia,request,policy,name,parameters=None,*,actor,authorize,query=()):
    from .orm_tools import sync_call
    target=redirect_policy_target(request,policy,name,parameters,query=query)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,target) is not True:raise PermissionError('Redirect denied')
    return inertia.redirect(request,target)

def redirect_policy_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(redirect_policy(policy),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def redirect_policy_require_digest(policy,expected):
    import hmac
    rows=redirect_policy(policy)
    if not isinstance(expected,str) or not hmac.compare_digest(redirect_policy_digest(rows),expected):raise ValueError('Redirect policy changed')
    return rows

def redirect_policy_require_response(response,request,policy,name,parameters=None,*,query=()):
    row=redirect_report(response)
    if row['target']!=redirect_policy_target(request,policy,name,parameters,query=query):raise ValueError('Redirect target mismatch')
    return row
