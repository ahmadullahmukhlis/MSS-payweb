def ordered_providers(providers):
    items=tuple(providers)
    by_type={type(p):p for p in items}
    if len(items)!=len(by_type):raise ValueError("Duplicate provider type")
    active=set()
    done=set()
    result=[]
    def visit(kind):
        if kind in done:return
        if kind in active:raise ValueError("Provider dependency cycle")
        if kind not in by_type:raise ValueError("Missing provider dependency")
        active.add(kind)
        provider=by_type[kind]
        for dependency in getattr(provider,"requires",()):visit(dependency)
        active.remove(kind)
        done.add(kind)
        result.append(provider)
    for kind in by_type:visit(kind)
    return tuple(result)

def provider_graph(providers):
    items=tuple(providers); result={type(p):tuple(getattr(p,"requires",())) for p in items}
    if len(result)!=len(items) or any(any(not isinstance(k,type) for k in v) for v in result.values()): raise ValueError("Invalid providers")
    return result

def provider_missing_dependencies(providers):
    graph=provider_graph(providers)
    return {k:tuple(d for d in v if d not in graph) for k,v in graph.items() if any(d not in graph for d in v)}

def provider_startup_layers(providers):
    items=ordered_providers(providers); levels={}; groups=[]
    for p in items:
        kind=type(p); level=max((levels[d]+1 for d in getattr(p,"requires",())),default=0); levels[kind]=level
        if level==len(groups): groups.append([])
        groups[level].append(p)
    return tuple(tuple(g) for g in groups)

def provider_dependents(providers,kind):
    graph=provider_graph(providers)
    if kind not in graph: raise KeyError(kind)
    return tuple(k for k,v in graph.items() if kind in v)

def provider_transitive_dependencies(providers,kind):
    items=ordered_providers(providers); graph=provider_graph(items)
    if kind not in graph: raise KeyError(kind)
    seen=set(); stack=list(graph[kind])
    while stack:
        k=stack.pop()
        if k not in seen: seen.add(k); stack.extend(graph[k])
    return tuple(type(p) for p in items if type(p) in seen)

def provider_impact(providers,changed):
    items=ordered_providers(providers); graph=provider_graph(items); affected=set(changed)
    if not affected<=graph.keys(): raise KeyError("Unknown provider")
    for p in items:
        k=type(p)
        if any(d in affected for d in graph[k]): affected.add(k)
    return tuple(p for p in items if type(p) in affected)

def provider_startup_subset(providers,targets):
    items=ordered_providers(providers); selected=set(targets)
    for k in tuple(selected): selected.update(provider_transitive_dependencies(items,k))
    return tuple(p for p in items if type(p) in selected)

def provider_shutdown_order(providers):
    return tuple(reversed(ordered_providers(providers)))

def provider_ready(providers,started):
    items=ordered_providers(providers); graph=provider_graph(items); done=set(started)
    if not done<=graph.keys() or any(not set(graph[k])<=done for k in done): raise ValueError("Invalid startup state")
    return tuple(p for p in items if type(p) not in done and set(graph[type(p)])<=done)

def provider_graph_changes(before,after):
    a,b=provider_graph(before),provider_graph(after)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}
