import pytest
from pyweb.json_serialization import loads, strict_loads, pointer_leaf_paths


@pytest.mark.parametrize("decode", [loads, strict_loads])
def test_exponent_overflow_rejected(decode):
    for raw in ("1e999", "-1e999", '{"n":1e999}'):
        with pytest.raises(ValueError):
            decode(raw)
    assert decode("1e2") == 100.0


def test_leaf_budget_and_empty_containers():
    assert pointer_leaf_paths({"a": [], "b": [1]}) == ("/a", "/b/0")
    with pytest.raises(ValueError, match="JSON node budget exceeded"):
        pointer_leaf_paths(list(range(100)), maximum=2)
