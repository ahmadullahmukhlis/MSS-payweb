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

def binding_dependency_graph(container,dependencies):
    if not isinstance(dependencies,dict) or len(dependencies)>1000:raise ValueError("Invalid dependency graph")
    keys=set(container.keys())
    if not dependencies.keys()<=keys:raise LookupError("Unknown binding")
    graph={}
    for key,values in dependencies.items():
        if not isinstance(values,(list,tuple)) or len(values)>1000 or len(set(values))!=len(values) or not set(values)<=keys:raise ValueError("Invalid dependency list")
        graph[key]=tuple(values)
    return graph

def binding_startup_order(container,dependencies):
    from graphlib import TopologicalSorter
    graph=binding_dependency_graph(container,dependencies)
    return tuple(TopologicalSorter(graph).static_order())

def binding_dependents(container,dependencies,key):
    graph=binding_dependency_graph(container,dependencies)
    if not container.bound(key):raise LookupError("Unknown binding")
    return tuple(k for k,values in graph.items() if key in values)

def binding_dependency_closure(container,dependencies,key):
    graph=binding_dependency_graph(container,dependencies)
    if not container.bound(key):raise LookupError("Unknown binding")
    binding_startup_order(container,graph)
    seen=set();stack=list(graph.get(key,()))
    while stack:
        item=stack.pop()
        if item not in seen:seen.add(item);stack.extend(graph.get(item,()))
    return tuple(k for k in binding_startup_order(container,graph) if k in seen)

def binding_scope_violations(container,dependencies):
    graph=binding_dependency_graph(container,dependencies)
    return tuple((k,d) for k in graph if container.lifetime(k) in ("singleton","instance") for d in binding_dependency_closure(container,graph,k) if container.lifetime(d)=="scoped")

def binding_validate_graph(container,dependencies):
    order=binding_startup_order(container,dependencies)
    if binding_scope_violations(container,dependencies):raise RuntimeError("Long-lived binding captures scoped dependency")
    return order

def binding_startup_resolve(container,dependencies):
    order=binding_validate_graph(container,dependencies)
    if any(container.lifetime(k)=="scoped" for k in order):raise RuntimeError("Cannot warm scoped binding")
    return resolve_required_bindings(container,order)

def binding_dependency_report(container,dependencies):
    order=binding_startup_order(container,dependencies)
    return {"order":order,"scope_violations":binding_scope_violations(container,dependencies),"readiness":binding_readiness(container,list(order))}

def binding_startup_checks(container,dependencies,checks):
    from .orm_tools import sync_call
    order=binding_validate_graph(container,dependencies)
    if not isinstance(checks,dict) or not checks.keys()<=set(order) or any(not callable(v) for v in checks.values()):raise ValueError("Invalid checks")
    values=binding_startup_resolve(container,dependencies)
    return {k:sync_call(check,values[k]) is True for k,check in checks.items()}

def binding_require_startup(container,dependencies,checks):
    results=binding_startup_checks(container,dependencies,checks)
    if not all(results.values()):raise RuntimeError("Binding readiness failed")
    return results


def binding_startup_waves(container,dependencies):
    """Return independent startup groups without resolving any factories."""
    from graphlib import TopologicalSorter
    graph=binding_dependency_graph(container,dependencies)
    sorter=TopologicalSorter(graph)
    sorter.prepare()
    waves=[]
    while sorter.is_active():
        ready=sorter.get_ready()
        waves.append(ready)
        sorter.done(*ready)
    return tuple(waves)


def binding_impact_plan(container,dependencies,changed):
    """Find the transitive dependents of changed bindings in startup order."""
    from itertools import islice
    graph=binding_dependency_graph(container,dependencies)
    order=binding_startup_order(container,graph)
    if isinstance(changed,(str,bytes)):
        raise ValueError("Expected changed key inventory")
    rows=tuple(islice(changed,1001))
    if len(rows)>1000 or len(set(rows))!=len(rows):
        raise ValueError("Invalid changed key inventory")
    if any(not container.bound(key) for key in rows):
        raise LookupError("Unknown binding")
    affected=set(rows)
    for key in order:
        if affected.intersection(graph.get(key,())):
            affected.add(key)
    selected=tuple(key for key in order if key in affected)
    selected+=tuple(key for key in rows if key not in order)
    return {"changed":rows,"startup":selected,"shutdown":tuple(reversed(selected))}
