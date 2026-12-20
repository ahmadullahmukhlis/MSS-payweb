import pytest
from pyweb import inertia_shared_prop_pipeline as m
def pipeline():return m.SharedProps([lambda request:{"a":request},lambda request:{"b":2}])

def test_validate_providers():
    with pytest.raises(ValueError):m.validate_providers([None])

def test_compose_providers():
    assert m.compose_providers(lambda r:{"a":1})(None)=={"a":1}

def test_extend_pipeline():
    assert m.extend_pipeline(pipeline(),lambda r:{"c":3})(1)=={"a":1,"b":2,"c":3}

def test_conditional_provider():
    assert m.conditional_provider(lambda r:False,lambda r:{"a":1})(None)=={}

def test_selected_provider():
    assert m.selected_provider(lambda r:{"a":1,"b":2},["a"])(None)=={"a":1}

def test_require_props():
    with pytest.raises(ValueError):m.require_props(pipeline(),1,["c"])

def test_bounded_pipeline():
    with pytest.raises(ValueError):m.bounded_pipeline(pipeline(),max_props=1)(1)

def test_pipeline_report():
    assert m.pipeline_report(pipeline(),1)["keys"]==("a","b")

def test_namespace_provider():
    assert m.namespace_provider("account",lambda r:{"id":1})(None)=={"account":{"id":1}}

def test_require_allowed_props():
    with pytest.raises(ValueError):m.require_allowed_props(pipeline(),1,["a"])
