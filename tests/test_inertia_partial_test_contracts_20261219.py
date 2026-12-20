import pytest
from pyweb import inertia_partial_request_test_helper as m
from starlette.responses import JSONResponse
def response(props=None):return JSONResponse({"component":"Home","props":props if props is not None else {"a":1},"version":"v1"},headers={"X-Inertia":"true"})

def test_validate_prop_names():
    with pytest.raises(ValueError):m.validate_prop_names(["__proto__"])

def test_validate_version():
    with pytest.raises(ValueError):m.validate_version("x\n")

def test_checked_headers():
    assert m.checked_headers("Home",only=["a","a"])["X-Inertia-Partial-Data"]=="a"

def test_only_headers():
    assert m.only_headers("Home",["a"])["X-Inertia-Partial-Data"]=="a"

def test_exclude_headers():
    assert m.exclude_headers("Home",["a"])["X-Inertia-Partial-Except"]=="a"

def test_reset_headers():
    assert m.reset_headers("Home",["a"])["X-Inertia-Reset"]=="a"

def test_read_page():
    assert m.read_page(response())["component"]=="Home"

def test_assert_props():
    assert m.assert_props(response(),required=["a"],excluded=["b"])=={"a":1}

def test_assert_component():
    with pytest.raises(AssertionError):m.assert_component(response(),"Other")

def test_partial_report():
    assert m.partial_report(response(),"Home",required=["a"])["count"]==1
