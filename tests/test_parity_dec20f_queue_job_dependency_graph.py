from itertools import repeat
import pytest
from pyweb.queue_job_dependency_graph import dependency_layers,dependency_order

def test_parallel_layers():
    assert dependency_layers({"a":[],"b":[],"c":["a","b"],"d":["c"]})==(("a","b"),("c",),("d",))
    with pytest.raises(ValueError):dependency_order({"a":repeat("a")})
    with pytest.raises(ValueError):dependency_layers({"a":["b"],"b":["a"]})
