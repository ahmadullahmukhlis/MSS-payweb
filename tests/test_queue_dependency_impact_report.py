import pytest
from pyweb.queue_job_dependency_graph import dependency_impact_report

def test_impact():
    graph={"a":[],"b":["a"],"c":["b"],"d":[]}
    result=dependency_impact_report(graph,["a"])
    assert result["affected"]==("a","b","c")
    assert result["downstream"]==("b","c")
    assert result["reverse"]==("c","b","a")
    assert dependency_impact_report(graph,[])["affected"]==()
    with pytest.raises(ValueError):dependency_impact_report(graph,["missing"])
    with pytest.raises(ValueError):dependency_impact_report(graph,["a","a"])
