import pytest
from pyweb import support_topological_layers as d

def test_dependency_planning():
    graph = {"app":["db","cache"],"db":["config"],"cache":["config"],"config":[]}
    assert d.dependency_edges(graph) == frozenset({("app","db"),("app","cache"),("db","config"),("cache","config")})
    assert d.dependency_subgraph(graph,["app","db"]) == {"app":{"db"},"db":set()}
    assert d.dependency_prerequisites(graph,["db"]) == {"db":{"config"},"config":set()}
    assert d.dependency_execution_plan(graph,["db"]) == ["config","db"]
    assert set(d.dependency_ready(graph,["config"])) == {"db","cache"}
    assert d.dependency_blocked(graph,["config"]) == {"app":frozenset({"db","cache"})}
    assert d.dependency_impact(graph,["db"]) == ["db","app"]
    assert d.dependency_level_map(graph) == {"config":0,"db":1,"cache":1,"app":2}
    assert d.dependency_critical_path(graph,{"app":1,"db":5,"cache":2,"config":1}) == {"weight":7,"path":("config","db","app")}
    assert d.dependency_graph_diff({"a":[]},{"a":["b"]}) == {"added_nodes":frozenset({"b"}),"removed_nodes":frozenset(),"added_edges":frozenset({("a","b")}),"removed_edges":frozenset()}
    with pytest.raises(ValueError):
        d.dependency_ready(graph,["db"])
    with pytest.raises(ValueError):
        d.dependency_execution_plan({"a":["b"],"b":["a"]},["a"])
