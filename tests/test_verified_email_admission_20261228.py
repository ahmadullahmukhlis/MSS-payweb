import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import auth_verified_email_dependency as m

def auth(state=1):
    return N(current_user=lambda:{"id":1},db=N(transaction=lambda:nullcontext(N(get=lambda *_:N(verified=state)))))

def test_malformed_identity_status_route():
    a=auth();a.current_user=lambda:{"id":True}
    app=FastAPI();app.include_router(m.verification_status_router(a))
    r=TestClient(app).get("/auth/email/verification-status")
    assert r.status_code==403 and r.headers["cache-control"]=="no-store"
    assert r.headers["vary"]=="Authorization, Cookie"

def test_storage_error_is_private():
    a=auth()
    def fail():raise RuntimeError("database-private")
    a.db.transaction=fail
    app=FastAPI();app.include_router(m.verification_status_router(a))
    r=TestClient(app).get("/auth/email/verification-status")
    assert r.status_code==503 and "database-private" not in r.text

def test_strict_persisted_flag():
    for state in (True,"1",1.0,2,None):
        assert m.verification_status(auth(state),1) is False
    assert m.verification_status(auth(),1)

def test_policy_failure_is_private():
    a=auth()
    def fail(*args):raise RuntimeError("private-policy")
    with pytest.raises(m.HTTPException) as e:m.verification_require_target(a,{"id":1},2,fail)
    assert e.value.status_code==503 and e.value.headers["Cache-Control"]=="no-store"

def test_batch_report_identity_validation():
    with pytest.raises(ValueError):m.verification_batch_report({True:True})
    with pytest.raises(ValueError):m.verification_batch_report({i:True for i in range(1,102)})
    with pytest.raises(ValueError):m.verification_batch_changes(None,{})
