import pytest
import asyncio
from types import SimpleNamespace
from pyweb.tenant_authorization_dependency import *
REQ=SimpleNamespace(path_params={"tenant_id":"alpha"})
def allow(*args): return True
def test_parameter():
    assert tenant_parameter("tenant_id")=="tenant_id"
def test_identifier():
    with pytest.raises(ValueError): tenant_identifier(" ")
def test_context():
    assert tenant_context(REQ,"u",allow)=={"tenant":"alpha","user":"u"}
    with pytest.raises(HTTPException): tenant_context(REQ,"u",lambda *a:1)
def test_dependency():
    assert tenant_context_dependency(lambda:"u",allow)(REQ,"u")["tenant"]=="alpha"
def test_selection():
    assert tenant_permission_selection(["read"])==("read",)
def test_permission():
    with pytest.raises(HTTPException): tenant_permission_context({"tenant":"alpha","user":"u"},["write"],lambda *a:False)
def test_permission_dependency():
    assert tenant_permission_dependency(lambda:None,["read"],allow)({"tenant":"alpha","user":"u"})["user"]=="u"
def test_all():
    assert not tenant_membership_all(allow,lambda *a:False)("u","alpha")
def test_any():
    assert tenant_membership_any(allow,lambda *a:False)("u","alpha")
def test_async():
    async def member(*a): return True
    assert asyncio.run(tenant_async_dependency(lambda:"u",member)(REQ,"u"))["tenant"]=="alpha"
