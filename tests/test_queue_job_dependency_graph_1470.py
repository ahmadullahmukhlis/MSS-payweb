import pytest
from pyweb.queue_job_dependency_graph import dependency_order
def test_graph():
    assert dependency_order({})==()
    assert dependency_order({"b":["a"],"a":[]})==("a","b")
    assert dependency_order({"a":[],"b":["a","a"]})==("a","b")
    with pytest.raises(ValueError): dependency_order({"a":["b"]})
    with pytest.raises(ValueError): dependency_order({"a":["b"],"b":["a"]})
