from .container import Container

def binding_inventory(container,*,lifetime=None,initialized=None):
    if not isinstance(container,Container):raise TypeError("Container required")
    if lifetime is not None and lifetime not in ("singleton","scoped","transient","instance"):raise ValueError("Invalid lifetime")
    if initialized is not None and type(initialized) is not bool:raise ValueError("Invalid initialization filter")
    with container._lock:
        rows=[]
        for key in container.keys():
            kind=container.lifetime(key)
            ready=container.resolved(key)
            if (lifetime is None or kind==lifetime) and (initialized is None or ready==initialized):
                rows.append({"key":key,"lifetime":kind,"initialized":ready})
        return rows


def binding_counts(container):
    from collections import Counter
    return dict(Counter(v['lifetime'] for v in binding_inventory(container)))


def binding_keys_for(container,lifetime):
    return tuple(v['key'] for v in binding_inventory(container,lifetime=lifetime))


def binding_missing(container,keys):
    from itertools import islice
    if isinstance(keys,(str,bytes)): raise ValueError('Expected keys')
    rows=tuple(islice(keys,1001))
    if len(rows)>1000: raise ValueError('Binding budget exceeded')
    return tuple(k for k in rows if not container.bound(k))


def require_bindings(container,keys):
    rows=tuple(keys) if isinstance(keys,(list,tuple)) and len(keys)<=1000 else None
    if rows is None or binding_missing(container,rows): raise LookupError('Required bindings missing')
    return rows


def binding_readiness(container,keys):
    rows=require_bindings(container,keys)
    return {k:{'lifetime':container.lifetime(k),'initialized':container.resolved(k)} for k in rows}


def resolve_required_bindings(container,keys):
    rows=require_bindings(container,keys)
    return {k:container.resolve(k) for k in rows}


def binding_uninitialized(container,*,lifetime=None):
    return tuple(v['key'] for v in binding_inventory(container,lifetime=lifetime,initialized=False))


def warm_singletons(container):
    keys=binding_uninitialized(container,lifetime='singleton')
    return resolve_required_bindings(container,keys)


def binding_inventory_diff(previous,current):
    a={v['key']:v for v in binding_inventory(previous)};b={v['key']:v for v in binding_inventory(current)}
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}


def binding_lifetime_gate(container,requirements):
    if not isinstance(requirements,dict) or len(requirements)>1000: raise ValueError('Invalid requirements')
    require_bindings(container,list(requirements))
    if any(container.lifetime(k)!=v for k,v in requirements.items()): raise RuntimeError('Binding lifetime mismatch')
    return binding_readiness(container,list(requirements))
