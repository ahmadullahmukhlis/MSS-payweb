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
