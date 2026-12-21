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
    rows=tuple(islice(layers,101))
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
    rows=tuple(islice(layers,101));values,sources=resolve_layers(rows)
    return {'keys':tuple(sorted(values)),'sources':sources,'overridden':overridden_keys(rows),'layers':tuple(n for n,_ in rows)}
