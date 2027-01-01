import pytest
from pyweb.json_serialization import strict_loads


def test_node_budget_counts_root_and_children():
    raw = '{"a":[1,2],"b":true}'
    assert strict_loads(raw, max_nodes=5) == {"a": [1, 2], "b": True}
    with pytest.raises(ValueError, match="JSON exceeds node budget"):
        strict_loads(raw, max_nodes=4)
    with pytest.raises(ValueError, match="JSON exceeds node budget"):
        strict_loads("[0,1,2]", max_nodes=2)
    with pytest.raises(ValueError):
        strict_loads("null", max_nodes=True)
    assert strict_loads("null", max_nodes=1) is None
