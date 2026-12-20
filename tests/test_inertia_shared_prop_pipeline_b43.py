import pytest
from pyweb.inertia_shared_prop_pipeline import SharedProps

def test_empty():
    assert SharedProps()(None)=={}

def test_merge():
    assert SharedProps([lambda r:{'a':1},lambda r:{'b':2}])(None)=={'a':1,'b':2}

def test_request_context():
    p=SharedProps([lambda r:{'a':r}]);assert p(1)!=p(2)

def test_duplicate():
    with pytest.raises(ValueError): SharedProps([lambda r:{'a':1}]*2)(None)

def test_reserved():
    with pytest.raises(ValueError): SharedProps([lambda r:{'constructor':1}])(None)

def test_non_mapping():
    with pytest.raises(ValueError): SharedProps([lambda r:[]])(None)

def test_provider_budget():
    with pytest.raises(ValueError): SharedProps([lambda r:{}]*2,max_providers=1)

def test_prop_budget():
    with pytest.raises(ValueError): SharedProps([lambda r:{'a':1,'b':2}],max_props=1)(None)

def test_async_provider():
    async def p(r): return {}
    with pytest.raises(TypeError): SharedProps([p])

def test_invalid_budget():
    with pytest.raises(ValueError): SharedProps(max_props=True)
