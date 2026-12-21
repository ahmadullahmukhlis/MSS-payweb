from collections import deque
from collections.abc import Mapping

def dependency_order(graph):
    if not isinstance(graph,Mapping): raise TypeError("Expected dependency mapping")
    if len(graph)>10000:raise ValueError('Job graph exceeds budget')
    if any(not isinstance(k,str) or not k for k in graph): raise ValueError("Invalid job name")
    edges={}
    followers={k:[] for k in graph}
    for job, deps in graph.items():
        if isinstance(deps,(str,bytes)): raise ValueError("Expected dependency collection")
        from itertools import islice
        raw=tuple(islice(deps,1001))
        if len(raw)>1000 or any(not isinstance(dep,str) for dep in raw):raise ValueError('Invalid dependencies')
        dependencies=tuple(dict.fromkeys(raw))
        if any(d not in graph for d in dependencies): raise ValueError("Unknown dependency")
        edges[job]=len(dependencies)
        for d in dependencies: followers[d].append(job)
    ready=deque(k for k in graph if edges[k]==0)
    result=[]
    while ready:
        job=ready.popleft()
        result.append(job)
        for child in followers[job]:
            edges[child]-=1
            if edges[child]==0: ready.append(child)
    if len(result)!=len(graph): raise ValueError("Cyclic dependency")
    return tuple(result)


def dependency_layers(graph):
    from itertools import islice
    if not isinstance(graph,Mapping) or len(graph)>10000:raise ValueError("Invalid job graph")
    normalized={}
    for job,deps in graph.items():
        if isinstance(deps,(str,bytes)):raise ValueError("Expected dependency collection")
        rows=tuple(islice(deps,1001))
        if len(rows)>1000:raise ValueError("Dependency budget exceeded")
        normalized[job]=rows
    order=dependency_order(normalized)
    depths={}
    layers=[]
    for job in order:
        depth=max((depths[dep]+1 for dep in normalized[job]),default=0)
        depths[job]=depth
        while len(layers)<=depth:layers.append([])
        layers[depth].append(job)
    return tuple(tuple(layer) for layer in layers)

def normalized_graph(graph):
    from itertools import islice
    if not isinstance(graph,Mapping) or len(graph)>10000: raise ValueError('Invalid graph')
    result={}
    for k,v in graph.items():
        if isinstance(v,(str,bytes)): raise ValueError('Expected dependencies')
        rows=tuple(islice(v,1001))
        if len(rows)>1000 or any(not isinstance(x,str) for x in rows): raise ValueError('Invalid dependencies')
        result[k]=tuple(dict.fromkeys(rows))
    dependency_order(result)
    return result

def root_jobs(graph):
    return tuple(k for k,v in normalized_graph(graph).items() if not v)

def terminal_jobs(graph):
    g=normalized_graph(graph);parents={x for rows in g.values() for x in rows}
    return tuple(k for k in g if k not in parents)

def dependencies_of(graph,job):
    return normalized_graph(graph)[job]

def dependents_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    return tuple(k for k,v in g.items() if job in v)

def ancestors_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    seen=set();pending=list(g[job])
    while pending:
        node=pending.pop()
        if node not in seen: seen.add(node);pending.extend(g[node])
    return tuple(k for k in dependency_order(g) if k in seen)

def descendants_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    seen={job}
    for k in dependency_order(g):
        if any(v in seen for v in g[k]): seen.add(k)
    return tuple(k for k in dependency_order(g) if k in seen and k!=job)

def ready_jobs(graph,completed):
    g=normalized_graph(graph)
    if not isinstance(completed,(list,tuple,set,frozenset)) or not set(completed)<=g.keys(): raise ValueError('Unknown completed job')
    done=set(completed)
    if any(not set(g[k])<=done for k in done): raise ValueError('Inconsistent completion set')
    return tuple(k for k in dependency_order(g) if k not in done and set(g[k])<=done)

def blocked_jobs(graph,failed):
    g=normalized_graph(graph)
    if not isinstance(failed,(list,tuple,set,frozenset)) or not set(failed)<=g.keys(): raise ValueError('Unknown failed job')
    blocked=set(failed)
    for k in dependency_order(g):
        if any(v in blocked for v in g[k]): blocked.add(k)
    return tuple(k for k in dependency_order(g) if k in blocked and k not in failed)

def dependency_report(graph):
    g=normalized_graph(graph)
    return {'jobs':len(g),'edges':sum(map(len,g.values())),'layers':dependency_layers(g),'roots':root_jobs(g),'terminals':terminal_jobs(g)}
