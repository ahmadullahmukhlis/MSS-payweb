import pytest
from pyweb.oauth_scope_delegation_contract import *
P=ScopePolicy(["read","write"])
def grant():return delegation_grant(P,"user","api","read write",100)
def test_identity():
    with pytest.raises(ValueError):delegation_identity(" x")
def test_time():
    with pytest.raises(ValueError):delegation_time(True)
def test_grant():assert grant().scopes=="read write"
def test_document():assert delegation_document(grant())["subject"]=="user"
def test_load():assert delegation_load(P,delegation_document(grant()))==grant()
def test_remaining():assert delegation_remaining(grant(),101)==0
def test_require():
    with pytest.raises(PermissionError):delegation_require(P,grant(),subject="user",audience="other",required=["read"],now=1)
def test_child():
    child=delegation_child(P,grant(),["read"],audience="api",ceiling=["read"],expires_at=90,now=1)
    assert child.scopes=="read" and child.expires_at==90
    with pytest.raises(PermissionError):delegation_child(P,grant(),["read"],audience="api",ceiling=["read"],expires_at=101,now=1)
def test_dependency():
    from fastapi import HTTPException
    fn=delegation_dependency(P,lambda _:None,audience="api",required=["read"],clock=lambda:1)
    with pytest.raises(HTTPException) as error:fn(None)
    assert error.value.status_code==401
def test_guard():
    fn=delegation_guard(P,lambda:42,audience="api",required=["read"],clock=lambda:1)
    assert fn(grant())==42
