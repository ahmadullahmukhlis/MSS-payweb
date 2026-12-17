import pytest
from pyweb import testing_fastapi_dependency_override_context as m
from types import SimpleNamespace
def dep():return 1
def replacement():return 2
def app():return SimpleNamespace(dependency_overrides={})

def test_validate_overrides():
    with pytest.raises(ValueError):m.validate_overrides({dep:1})

def test_override_snapshot():
    assert m.override_snapshot(app())=={}

def test_override_exists():
    assert not m.override_exists(app(),dep)

def test_require_override():
    with pytest.raises(LookupError):m.require_override(app(),dep)

def test_override_changes():
    assert m.override_changes({},{dep:replacement})["added"]==(dep,)

def test_assert_restored():
    assert m.assert_restored(app(),{})

def test_scoped_overrides():
    a=app()
    with m.scoped_overrides(a,{dep:replacement}):assert m.require_override(a,dep) is replacement
    assert m.assert_restored(a,{})

def test_override_value():
    a=app()
    with m.override_value(a,dep,3):assert m.require_override(a,dep)()==3

def test_override_error():
    a=app()
    with m.override_error(a,dep,lambda:ValueError("test")):
        with pytest.raises(ValueError):m.require_override(a,dep)()

def test_without_overrides():
    a=app();a.dependency_overrides[dep]=replacement
    with m.without_overrides(a):assert not m.override_exists(a,dep)
    assert m.require_override(a,dep) is replacement
