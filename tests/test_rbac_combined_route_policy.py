import pytest
from fastapi import HTTPException
from pyweb.authorization import Authorization
def test_access(monkeypatch):
    class A:
        def current_user(self):return {"id":1}
    s=Authorization(None)
    monkeypatch.setattr(s,"user_access_report",lambda uid:{"roles":("admin",),"permissions":{"read":("admin",)}})
    assert s.require_access(A(),roles=["admin"],permissions=["read"])({"id":1})=={"id":1}
    with pytest.raises(HTTPException):s.require_access(A(),roles=["admin"],permissions=["write"])({"id":1})
    with pytest.raises(ValueError):s.require_access(A(),roles=["admin","admin"],permissions=["read"])
