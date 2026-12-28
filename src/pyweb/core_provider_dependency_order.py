from itertools import islice
from collections.abc import Mapping

def _inventory(values,maximum=10000):
    if isinstance(values,(str,bytes,Mapping)):raise ValueError("Invalid provider inventory")
    try:rows=tuple(islice(iter(values),maximum+1))
    except TypeError:raise ValueError("Invalid provider inventory") from None
    if len(rows)>maximum:raise ValueError("Provider inventory exceeded")
    return rows

def _snapshot(providers):
    items=_inventory(providers)
    by_type={type(p):p for p in items}
    if len(items)!=len(by_type):raise ValueError("Duplicate provider type")
    graph={}
    for kind,provider in by_type.items():
        requires=_inventory(getattr(provider,"requires",()),1000)
        if any(not isinstance(k,type) for k in requires) or len(set(requires))!=len(requires):raise ValueError("Invalid provider dependencies")
        graph[kind]=requires
    if sum(map(len,graph.values()))>100000:raise ValueError("Provider dependency budget exceeded")
    return by_type,graph

def _ordered(providers):
    by_type,graph=_snapshot(providers)
    if any(d not in graph for deps in graph.values() for d in deps):raise ValueError("Missing provider dependency")
    active=set();done=set();result=[]
    for root in graph:
        if root in done:continue
        stack=[(root,iter(graph[root]))];active.add(root)
        while stack:
            kind,deps=stack[-1]
            dependency=next(deps,None)
            if dependency is None:
                stack.pop();active.remove(kind);done.add(kind);result.append(by_type[kind]);continue
            if dependency in done:continue
            if dependency in active:raise ValueError("Provider dependency cycle")
            active.add(dependency);stack.append((dependency,iter(graph[dependency])))
    return tuple(result),graph

def ordered_providers(providers):
    return _ordered(providers)[0]

def provider_graph(providers):
    return _snapshot(providers)[1]

def provider_missing_dependencies(providers):
    graph=provider_graph(providers)
    return {k:tuple(d for d in v if d not in graph) for k,v in graph.items() if any(d not in graph for d in v)}

def provider_startup_layers(providers):
    items,graph=_ordered(providers);levels={};groups=[]
    for p in items:
        kind=type(p);level=max((levels[d]+1 for d in graph[kind]),default=0);levels[kind]=level
        if level==len(groups): groups.append([])
        groups[level].append(p)
    return tuple(tuple(g) for g in groups)

def provider_dependents(providers,kind):
    graph=provider_graph(providers)
    if kind not in graph: raise KeyError(kind)
    return tuple(k for k,v in graph.items() if kind in v)

def provider_transitive_dependencies(providers,kind):
    items,graph=_ordered(providers)
    if kind not in graph: raise KeyError(kind)
    seen=set(); stack=list(graph[kind])
    while stack:
        k=stack.pop()
        if k not in seen: seen.add(k); stack.extend(graph[k])
    return tuple(type(p) for p in items if type(p) in seen)

def provider_impact(providers,changed):
    items,graph=_ordered(providers); affected=set(_inventory(changed))
    if not affected<=graph.keys(): raise KeyError("Unknown provider")
    for p in items:
        k=type(p)
        if any(d in affected for d in graph[k]): affected.add(k)
    return tuple(p for p in items if type(p) in affected)

def provider_startup_subset(providers,targets):
    items,graph=_ordered(providers);selected=set(_inventory(targets))
    if not selected<=graph.keys():raise KeyError("Unknown provider")
    stack=list(selected)
    while stack:
        for dep in graph[stack.pop()]:
            if dep not in selected:selected.add(dep);stack.append(dep)
    return tuple(p for p in items if type(p) in selected)

def provider_shutdown_order(providers):
    return tuple(reversed(ordered_providers(providers)))

def provider_ready(providers,started):
    items,graph=_ordered(providers); done=set(started)
    if not done<=graph.keys() or any(not set(graph[k])<=done for k in done): raise ValueError("Invalid startup state")
    return tuple(p for p in items if type(p) not in done and set(graph[type(p)])<=done)

def provider_graph_changes(before,after):
    a,b=provider_graph(before),provider_graph(after)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def provider_types(providers):
    return tuple(type(p) for p in ordered_providers(providers))

def provider_blockers(providers,started):
    items,graph=_ordered(providers);done=set(started)
    provider_ready(items,done)
    return {k:tuple(d for d in v if d not in done) for k,v in graph.items() if k not in done}

def provider_transitive_dependents(providers,kind):
    items,graph=_ordered(providers)
    if kind not in graph:raise KeyError(kind)
    return tuple(type(p) for p in provider_impact(items,[kind]) if type(p) is not kind)

def provider_stop_subset(providers,targets):
    items=ordered_providers(providers);affected=provider_impact(items,targets)
    return tuple(reversed(affected))

def provider_shutdown_ready(providers,started):
    items,graph=_ordered(providers);done=set(started)
    provider_ready(items,done)
    needed={dep for k in done for dep in graph[k]}
    return tuple(p for p in reversed(items) if type(p) in done-needed)

def provider_startup_progress(providers,started):
    items=ordered_providers(providers);done=set(started);ready=provider_ready(items,done)
    return {'total':len(items),'started':len(done),'remaining':len(items)-len(done),'ready':tuple(type(p) for p in ready)}

def provider_require_started(providers,started,targets):
    items=ordered_providers(providers);done=set(started);provider_ready(items,done)
    required={type(p) for p in provider_startup_subset(items,targets)}
    if not required<=done:raise RuntimeError('Required providers not started')
    return tuple(p for p in items if type(p) in required)

def provider_restart_plan(providers,changed,started):
    items=ordered_providers(providers);done=set(started);provider_ready(items,done)
    affected=tuple(p for p in provider_impact(items,changed) if type(p) in done)
    return {'stop':tuple(reversed(affected)),'start':affected}

def provider_validate_start_sequence(providers,sequence):
    items=ordered_providers(providers);done=set()
    for kind in _inventory(sequence):
        if kind not in {type(p) for p in provider_ready(items,done)}:raise ValueError('Invalid startup sequence')
        done.add(kind)
    return provider_startup_progress(items,done)

def provider_validate_stop_sequence(providers,started,sequence):
    items=ordered_providers(providers);done=set(started);provider_ready(items,done)
    for kind in _inventory(sequence):
        if kind not in {type(p) for p in provider_shutdown_ready(items,done)}:raise ValueError('Invalid shutdown sequence')
        done.remove(kind)
    return tuple(type(p) for p in items if type(p) in done)

def provider_startup_costs(providers,costs):
    """Compute earliest completion of each provider and the critical startup duration."""
    import math
    items,graph=_ordered(providers)
    if not isinstance(costs,dict) or set(costs)!=set(graph) or any(type(v) not in (int,float) or not 0<=v<=86400 for v in costs.values()):raise ValueError("Invalid provider costs")
    finish={}
    for provider in items:
        kind=type(provider);finish[kind]=max((finish[d] for d in graph[kind]),default=0)+costs[kind]
    return {"completion":finish,"duration":max(finish.values(),default=0)}
