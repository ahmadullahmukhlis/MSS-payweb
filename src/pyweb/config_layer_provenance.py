from collections.abc import Mapping

def resolve_layers(layers):
    values, sources = {}, {}
    seen=set()
    for index,(name, layer) in enumerate(layers):
        if index>=100:raise ValueError('Too many configuration layers')
        if not isinstance(name,str) or not name or not isinstance(layer,Mapping):
            raise ValueError("Invalid configuration layer")
        if name in seen or len(layer)>10000:raise ValueError('Invalid configuration layer inventory')
        seen.add(name)
        for key,value in layer.items():
            if not isinstance(key,str) or not key:
                raise ValueError("Invalid configuration key")
            values[key]=value
            sources[key]=name
    return values,sources


def layer_history(layers):
    from itertools import islice
    rows=tuple(islice(layers,101))
    resolve_layers(rows)
    history={}
    for name,layer in rows:
        for key in layer:history.setdefault(key,[]).append(name)
    return {key:tuple(sources) for key,sources in history.items()}


def require_layer_keys(layers,keys):
    if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid required keys')
    values,sources=resolve_layers(layers)
    if not set(keys)<=values.keys(): raise ValueError('Required configuration missing')
    return {k:values[k] for k in keys}


def source_keys(layers,name):
    _,sources=resolve_layers(layers)
    return tuple(sorted(k for k,v in sources.items() if v==name))


def overridden_keys(layers):
    return tuple(sorted(k for k,v in layer_history(layers).items() if len(v)>1))


def layer_conflicts(layers,protected):
    if not isinstance(protected,(tuple,list,set,frozenset)) or len(protected)>1000 or any(not isinstance(k,str) for k in protected): raise ValueError('Invalid protected keys')
    return tuple(k for k in overridden_keys(layers) if k in protected)


def resolve_protected(layers,protected):
    from itertools import islice
    rows=layer_inventory(layers)
    if layer_conflicts(rows,protected): raise ValueError('Protected configuration overridden')
    return resolve_layers(rows)


def layer_source_changes(before,after):
    _,a=resolve_layers(before);_,b=resolve_layers(after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def layer_value_changes(before,after):
    a,_=resolve_layers(before);b,_=resolve_layers(after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def select_layer(layers,name):
    from itertools import islice
    rows=tuple(islice(layers,101));resolve_layers(rows)
    for layer,values in rows:
        if layer==name: return dict(values)
    raise KeyError(name)


def resolve_allowed(layers,allowed):
    if not isinstance(allowed,(tuple,list,set,frozenset)) or len(allowed)>10000 or any(not isinstance(k,str) for k in allowed): raise ValueError('Invalid allowed keys')
    values,sources=resolve_layers(layers)
    if not values.keys()<=set(allowed): raise ValueError('Unexpected configuration key')
    return values,sources


def provenance_report(layers):
    from itertools import islice
    rows=layer_inventory(layers);values,sources=resolve_layers(rows)
    return {'keys':tuple(sorted(values)),'sources':sources,'overridden':overridden_keys(rows),'layers':tuple(n for n,_ in rows)}


def source_policy(allowed_sources):
    if not isinstance(allowed_sources,Mapping) or len(allowed_sources)>1000:raise ValueError('Invalid source policy')
    result={}
    for key,names in allowed_sources.items():
        if not isinstance(key,str) or not key or not isinstance(names,(list,tuple,set,frozenset)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names):raise ValueError('Invalid source policy')
        result[key]=frozenset(names)
    return result


def source_violations(layers,allowed_sources):
    policy=source_policy(allowed_sources);values,sources=resolve_layers(layers)
    return tuple(sorted(k for k,n in sources.items() if k in policy and n not in policy[k]))


def require_trusted_sources(layers,allowed_sources):
    from itertools import islice
    rows=tuple(islice(layers,101))
    if source_violations(rows,allowed_sources):raise ValueError('Untrusted configuration source')
    return resolve_layers(rows)


def layer_required_sources(layers,required):
    policy=source_policy(required);_,sources=resolve_layers(layers)
    return tuple(sorted(k for k in policy if sources.get(k) not in policy[k]))


def require_source_contract(layers,required):
    from itertools import islice
    rows=layer_inventory(layers)
    if layer_required_sources(rows,required):raise ValueError('Required source missing')
    return resolve_layers(rows)


def layer_override_report(layers):
    history=layer_history(layers)
    return {k:v for k,v in sorted(history.items()) if len(v)>1}


def layer_key_origins(layers,keys):
    if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys):raise ValueError('Invalid keys')
    _,sources=resolve_layers(layers)
    return {k:sources.get(k) for k in keys}


def layer_source_counts(layers):
    from collections import Counter
    _,sources=resolve_layers(layers)
    return dict(sorted(Counter(sources.values()).items()))


def source_history_violations(layers,allowed_sources):
    policy=source_policy(allowed_sources);history=layer_history(layers)
    return tuple(sorted(k for k in history if k in policy and not set(history[k])<=policy[k]))


def resolve_strict_sources(layers,allowed_sources):
    from itertools import islice
    rows=layer_inventory(layers)
    if source_history_violations(rows,allowed_sources) or layer_required_sources(rows,allowed_sources):raise ValueError('Source contract failed')
    return resolve_layers(rows)

def layer_inventory(layers):
    from itertools import islice
    rows=[]
    for name,values in islice(layers,101):
        if len(rows)>=100 or not isinstance(values,Mapping) or len(values)>10000:
            raise ValueError("Invalid configuration layer inventory")
        rows.append((name,dict(values)))
    resolve_layers(rows)
    return tuple(rows)

def layer_validate_order(layers,expected):
    rows=layer_inventory(layers)
    if not isinstance(expected,(list,tuple)) or len(expected)>100 or tuple(n for n,_ in rows)!=tuple(expected): raise ValueError('Layer order mismatch')
    return rows

def layer_required_keys_by_source(layers,required):
    policy=source_policy(required);rows=layer_inventory(layers);history=layer_history(rows)
    return tuple(sorted(k for k,v in policy.items() if not v<=set(history.get(k,()))))

def layer_require_history(layers,required):
    rows=layer_inventory(layers)
    if layer_required_keys_by_source(rows,required): raise ValueError('Required source history missing')
    return resolve_layers(rows)

def layer_override_budget(layers,*,maximum):
    if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError('Invalid override budget')
    rows=layer_override_report(layers)
    if len(rows)>maximum: raise ValueError('Override budget exceeded')
    return rows

def layer_source_document(layers):
    rows=layer_inventory(layers);return {'order':tuple(n for n,_ in rows),'sources':resolve_layers(rows)[1],'history':layer_history(rows)}

def layer_provenance_digest(layers):
    import hashlib,json
    return hashlib.sha256(json.dumps(layer_source_document(layers),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def layer_require_digest(layers,expected):
    import hmac,re
    rows=layer_inventory(layers)
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(layer_provenance_digest(rows),expected): raise ValueError('Provenance mismatch')
    return resolve_layers(rows)

def layer_release_report(layers,*,required,protected=()):
    rows=layer_inventory(layers);missing=layer_required_sources(rows,required);conflicts=layer_conflicts(rows,protected)
    return {'missing_sources':missing,'protected_conflicts':conflicts,'ready':not missing and not conflicts}

def layer_release_gate(layers,*,required,protected=()):
    rows=layer_inventory(layers)
    if not layer_release_report(rows,required=required,protected=protected)['ready']: raise ValueError('Configuration release denied')
    return resolve_layers(rows)


def layer_write_policy(policy):
    if not isinstance(policy,Mapping) or not 1<=len(policy)<=100:raise ValueError("Invalid layer policy")
    return source_policy(policy)

def layer_write_violations(layers,policy):
    from itertools import islice
    rows=layer_inventory(layers);policy=layer_write_policy(policy)
    return {n:tuple(sorted(k for k in v if k not in policy.get(n,()))) for n,v in rows if n not in policy or not set(v)<=policy[n]}

def layer_write_resolve(layers,policy):
    from itertools import islice
    rows=layer_inventory(layers)
    if layer_write_violations(rows,policy):raise PermissionError("Layer writes denied")
    return resolve_layers(rows)

def layer_write_report(layers,policy):
    from itertools import islice
    rows=layer_inventory(layers);bad=layer_write_violations(rows,policy)
    return {"ready":not bad,"violations":bad,"provenance":provenance_report(rows)}

def layer_write_add(layers,name,values,policy):
    from itertools import islice
    rows=tuple(islice(layers,101))+((name,dict(values)),)
    layer_write_resolve(rows,policy)
    return rows

def layer_write_replace(layers,name,values,policy):
    from itertools import islice
    rows=tuple(islice(layers,101));resolve_layers(rows)
    if name not in {n for n,_ in rows}:raise KeyError(name)
    result=tuple((n,dict(values) if n==name else v) for n,v in rows)
    layer_write_resolve(result,policy)
    return result

def layer_write_remove(layers,name,policy):
    from itertools import islice
    rows=tuple(islice(layers,101));resolve_layers(rows)
    if name not in {n for n,_ in rows}:raise KeyError(name)
    result=tuple((n,v) for n,v in rows if n!=name);layer_write_resolve(result,policy)
    return result

def layer_write_change_report(previous,current,policy):
    from itertools import islice
    a,b=(layer_inventory(v) for v in (previous,current))
    layer_write_resolve(a,policy);layer_write_resolve(b,policy)
    return {"sources":layer_source_changes(a,b),"values":layer_value_changes(a,b)}

def layer_write_authorized(layers,policy,*,actor,authorize):
    from .orm_tools import sync_call
    from itertools import islice
    rows=layer_inventory(layers);layer_write_resolve(rows,policy)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n,k) is not True for n,v in rows for k in v):raise PermissionError("Layer denied")
    return resolve_layers(rows)

def layer_write_gate(load,policy):
    from .orm_tools import sync_call
    policy=layer_write_policy(policy)
    return lambda:layer_write_report(sync_call(load),policy)["ready"]
