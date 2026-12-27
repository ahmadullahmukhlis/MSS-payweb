import pytest
from fastapi import HTTPException
from pyweb.authorization import Authorization

class Auth:
    def current_user(self):return {"id":1}

def test_dependencies(monkeypatch):
    service=Authorization(None)
    monkeypatch.setattr(service,"permissions",lambda uid:["read"])
    monkeypatch.setattr(service,"roles",lambda uid:["admin"])
    assert service.require_any(Auth(),"read","write")({"id":1})=={"id":1}
    assert service.require_roles(Auth(),"admin","editor",any_role=True)({"id":1})=={"id":1}
    with pytest.raises(HTTPException):service.require_roles(Auth(),"admin","editor")({"id":1})
    with pytest.raises(ValueError):service.require_any(Auth(),"read","read")
    with pytest.raises(ValueError):service.require_roles(Auth(),"admin",any_role=1)
