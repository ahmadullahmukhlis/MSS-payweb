from collections.abc import Mapping

def _graph(graph):
    result={k:set(v) for k,v in graph.items()}
    for dependency in set().union(*result.values()) if result else set(): result.setdefault(dependency,set())
    return result

def dependency_layers(graph):
    g=_graph(graph)
    result=[]
    while g:
        ready=[k for k,v in g.items() if not v]
        if not ready: raise ValueError('Dependency cycle')
        result.append(tuple(ready))
        for k in ready: del g[k]
        for v in g.values(): v.difference_update(ready)
    return result


def dependency_order(graph):
    return [k for layer in dependency_layers(graph) for k in layer]


def dependency_cycle(graph):
    try: dependency_layers(graph)
    except ValueError: return True
    return False


def dependency_roots(graph):
    return {k for k,v in _graph(graph).items() if not v}


def dependency_leaves(graph):
    g=_graph(graph)
    return set(g)-set().union(*g.values())


def dependency_reverse(graph):
    g=_graph(graph)
    r={k:set() for k in g}
    for k,values in g.items():
        for v in values: r[v].add(k)
    return r


def dependency_closure(graph,node):
    g=_graph(graph)
    seen=set(); stack=list(g[node])
    while stack:
        k=stack.pop()
        if k not in seen:
            seen.add(k); stack.extend(g[k])
    seen.discard(node)
    return seen


def dependency_dependents(graph,node):
    return dependency_closure(dependency_reverse(graph),node)


def dependency_depth(graph):
    return len(dependency_layers(graph))


def dependency_width(graph):
    return max(map(len,dependency_layers(graph)),default=0)
