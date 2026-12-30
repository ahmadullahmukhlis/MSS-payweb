import pytest
from fastapi import HTTPException
import pyweb.auth_guards as guards


def test_required_field_policy_cannot_change_during_projection(monkeypatch):
    principal=guards.Principal(1,{"role":"user"})
    fields=["role","missing"]
    original=guards.principal_project
    def project(principal,selected):
        fields.remove("missing")
        return original(principal,selected)
    monkeypatch.setattr(guards,"principal_project",project)
    with pytest.raises(HTTPException) as exc:
        guards.principal_required_fields(principal,fields)
    assert exc.value.status_code==403


def test_required_field_projection_preserves_valid_fields():
    principal=guards.Principal(1,{"role":"user"})
    assert guards.principal_required_fields(principal,["role"])=={"id":1,"role":"user"}
