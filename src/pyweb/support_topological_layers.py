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


def dependency_edges(graph):
    return frozenset((node, dependency) for node, values in _graph(graph).items() for dependency in values)


def dependency_subgraph(graph, nodes):
    g = _graph(graph)
    selected = set(nodes)
    if not selected <= set(g):
        raise KeyError("Unknown dependency node")
    return {node: g[node] & selected for node in g if node in selected}


def dependency_prerequisites(graph, nodes):
    g = _graph(graph)
    selected = set(nodes)
    for node in tuple(selected):
        selected.update(dependency_closure(g, node))
    return dependency_subgraph(g, selected)


def dependency_execution_plan(graph, targets):
    return dependency_order(dependency_prerequisites(graph, targets))


def dependency_ready(graph, completed):
    g = _graph(graph)
    done = set(completed)
    if not done <= set(g) or any(not g[node] <= done for node in done):
        raise ValueError("Invalid completed dependency set")
    return tuple(node for node, dependencies in g.items() if node not in done and dependencies <= done)


def dependency_blocked(graph, completed):
    g = _graph(graph)
    ready = set(dependency_ready(g, completed))
    done = set(completed)
    return {node: frozenset(deps - done) for node, deps in g.items() if node not in done and node not in ready}


def dependency_impact(graph, changed):
    g = _graph(graph)
    affected = set(changed)
    for node in tuple(affected):
        affected.update(dependency_dependents(g, node))
    return dependency_order(dependency_subgraph(g, affected))


def dependency_level_map(graph):
    return {node: level for level, nodes in enumerate(dependency_layers(graph)) for node in nodes}


def dependency_critical_path(graph, weights):
    g = _graph(graph)
    if not isinstance(weights, Mapping) or set(weights) != set(g) or any(type(v) is not int or v < 0 for v in weights.values()):
        raise ValueError("Expected nonnegative node weights")
    totals, paths = {}, {}
    for node in dependency_order(g):
        previous = max(g[node], key=lambda dep: totals[dep], default=None)
        totals[node] = weights[node] + (totals[previous] if g[node] else 0)
        paths[node] = (*paths[previous], node) if g[node] else (node,)
    if not totals:
        return {"weight": 0, "path": ()}
    end = max(totals, key=totals.get)
    return {"weight": totals[end], "path": paths[end]}


def dependency_graph_diff(before, after):
    a, b = _graph(before), _graph(after)
    left, right = dependency_edges(a), dependency_edges(b)
    return {"added_nodes": frozenset(b.keys() - a.keys()), "removed_nodes": frozenset(a.keys() - b.keys()),
            "added_edges": right - left, "removed_edges": left - right}
