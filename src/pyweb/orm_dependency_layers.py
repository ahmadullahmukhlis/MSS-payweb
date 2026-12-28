"""Plan parallel dependency layers, identify cycles, isolate blocked dependents, find source nodes and trace critical paths. Row positions are zero-based in caller-supplied query order."""

from .orm_query_projection_records import project


def dependency_layers(query, left, right, *, max_rows=1000):
    """Plan parallel dependency layers, identify cycles, isolate blocked dependents, find source nodes and trace critical paths. Pass a deterministic order for sequence operations."""
    rows = project(query, left, right, max_rows=max_rows)
    pairs = [(row[left], row[right]) for row in rows]
    from graphlib import TopologicalSorter, CycleError
    parents = {}
    for parent, child in pairs:
        parents.setdefault(parent, set())
        parents.setdefault(child, set()).add(parent)
    sorter = TopologicalSorter(parents)
    cycle = []
    try:
        sorter.prepare()
    except CycleError as exc:
        cycle = exc.args[1]
    layers, depth, predecessor = [], {}, {}
    while sorter.is_active():
        layer = sorter.get_ready()
        layers.append(layer)
        for node in layer:
            depth[node] = len(layers)
            if parents[node]:
                predecessor[node] = max(parents[node], key=depth.get)
        sorter.done(*layer)
    path = []
    if layers:
        path.append(layers[-1][0])
        while path[-1] in predecessor:
            path.append(predecessor[path[-1]])
    return dict(layers=layers, cycle=cycle, blocked=set(parents).difference(depth),
                sources=[k for k, v in parents.items() if not v], critical=path[::-1])
