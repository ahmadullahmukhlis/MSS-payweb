from collections import deque
from collections.abc import Mapping

def dependency_order(graph):
    if not isinstance(graph,Mapping): raise TypeError("Expected dependency mapping")
    if any(not isinstance(k,str) or not k for k in graph): raise ValueError("Invalid job name")
    edges={}
    followers={k:[] for k in graph}
    for job, deps in graph.items():
        if isinstance(deps,str): raise ValueError("Expected dependency collection")
        dependencies=tuple(dict.fromkeys(deps))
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
