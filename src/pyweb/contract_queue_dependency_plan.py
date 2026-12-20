def _graph(graph):
    if not isinstance(graph,dict) or len(graph)>10000:
        raise ValueError("Invalid dependency graph")
    result={}
    for key,values in graph.items():
        if not isinstance(key,str) or not key or not isinstance(values,(list,tuple)) or any(not isinstance(v,str) or v not in graph for v in values):
            raise ValueError("Invalid dependency")
        result[key]=set(values)
    return result

def ready_jobs(graph,completed=()):
    graph=_graph(graph)
    done=set(completed)
    if not done<=graph.keys():
        raise ValueError("Unknown completed job")
    return tuple(k for k in graph if k not in done and graph[k]<=done)

def dependency_layers(graph):
    graph=_graph(graph)
    done=set()
    layers=[]
    while len(done)<len(graph):
        ready=tuple(k for k in graph if k not in done and graph[k]<=done)
        if not ready:
            raise ValueError("Dependency cycle")
        layers.append(ready)
        done.update(ready)
    return tuple(layers)

def execution_order(graph):
    return tuple(k for layer in dependency_layers(graph) for k in layer)

def blocked_jobs(graph,completed=()):
    graph=_graph(graph)
    done=set(completed)
    if not done<=graph.keys():
        raise ValueError("Unknown completed job")
    return tuple(k for k in graph if k not in done and not graph[k]<=done)

def dependency_depth(graph):
    return len(dependency_layers(graph))
