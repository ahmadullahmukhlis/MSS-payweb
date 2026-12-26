import pytest
from pyweb.cache_key_component_codec import key_encode, key_rebase_plan

def test_rebase_plan():
    a,b,c = [key_encode(v) for v in [["old","a"],["old","b"],["other","c"]]]
    plan = key_rebase_plan([a,b,c],["old"],["new"])
    assert plan["moves"] == {a:key_encode(["new","a"]),b:key_encode(["new","b"])}
    assert plan["matched"] == 2 and plan["untouched"] == 1

def test_noop():
    a = key_encode(["old","a"])
    assert key_rebase_plan([a],["old"],["old"]) == {"moves":{},"matched":1,"untouched":1}

def test_collision_and_budget():
    a,b = key_encode(["old","a"]),key_encode(["new","a"])
    with pytest.raises(ValueError,match="collision"):
        key_rebase_plan([a,b],["old"],["new"])
    with pytest.raises(ValueError):
        key_rebase_plan([a,a],["old"],["new"])
    with pytest.raises(ValueError):
        key_rebase_plan([a,b],["old"],["new"],maximum_keys=1)
    with pytest.raises(ValueError):
        key_rebase_plan([a],["old"],["new","nested"],max_components=2)
