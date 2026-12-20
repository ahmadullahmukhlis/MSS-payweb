import pytest
from pyweb import inertia_page_response_size_budget as m
from starlette.responses import Response
from unittest.mock import patch

def test_validate_budget():
    with pytest.raises(ValueError):m.validate_budget(100)

def test_response_bytes():
    assert m.response_bytes(Response(b"abc"))==3

def test_remaining_bytes():
    assert m.remaining_bytes(Response(b"a"),1024)==1023

def test_fits_budget():
    assert not m.fits_budget(Response(b"a"*1025),1024)

def test_budget_report():
    assert m.budget_report(Response(b"a"),1024)["fits"]

def test_require_budget():
    with pytest.raises(ValueError):m.require_budget(Response(b"a"*1025),1024)

def test_limit_response():
    assert m.limit_response(Response(b"a"*1025),1024).status_code==500

def test_budget_policies():
    with pytest.raises(ValueError):m.budget_policies({"Home":1})

def test_component_budget():
    assert m.component_budget("Home",{"Home":2048})==2048

def test_ComponentBoundedInertia():
    with patch.object(m.Inertia,"render",return_value=Response(b"a"*1025)):
        assert m.ComponentBoundedInertia(policies={"Home":1024}).render(None,"Home").status_code==500
