import pytest
from pyweb import inertia_request_prop_context as m
from unittest.mock import patch
def principal():return {"id":1,"name":"User","secret":"hidden"}

def test_validate_fields():
    with pytest.raises(ValueError):m.validate_fields(["__proto__"])

def test_project_identity():
    assert m.project_identity(principal(),["id"])=={"id":1}

def test_identity_projector():
    assert m.identity_projector(["name"])(principal())=={"name":"User"}

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity({"id":{"secret":"x"}})

def test_auth_props():
    assert m.auth_props(principal(),m.identity_projector(["id"]))=={"auth":{"user":{"id":1}}}

def test_combine_props():
    with pytest.raises(ValueError):m.combine_props({"auth":1},{"auth":{}})

def test_guest_props():
    assert m.guest_props({"a":1})=={"a":1,"auth":{"user":None}}

def test_render_guest():
    with patch.object(m.ContextInertia,"render",return_value="ok") as f:
        assert m.render_guest(m.ContextInertia(),None,"Home")=="ok"
        assert f.call_args.args[2]["auth"]["user"] is None

def test_render_checked():
    with pytest.raises(PermissionError):m.render_checked(m.ContextInertia(),None,"Home",principal=principal(),project=lambda p:p,authorize=lambda *a:False)

def test_projection_report():
    assert m.projection_report(principal(),m.identity_projector(["id"]))["fields"]==("id",)
