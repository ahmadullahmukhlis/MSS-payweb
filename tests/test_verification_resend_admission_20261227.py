from contextlib import nullcontext
from types import SimpleNamespace as N

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import auth_email_verification_resend as m


def client_for(user, *, allowed=True, deliver=None, issue=None, verified=False):
    sent=[]; issued=[]
    class Session:
        def get(self,model,uid):
            return N(email="actual@example.org") if model is m.User else N(verified=int(verified))
    def allow(key):
        if isinstance(allowed,Exception):raise allowed
        return allowed
    def generate(uid,*,expected_email):
        issued.append((uid,expected_email))
        return ("actual@example.org","token")
    auth=N(db=N(transaction=lambda:nullcontext(Session())),limiter=N(allow=allow),
           accounts=N(issue_verification_for_user=issue or generate),current_user=lambda:user)
    app=FastAPI()
    app.include_router(m.resend_router(auth,deliver or (lambda *args:sent.append(args))))
    return TestClient(app), sent, issued


@pytest.mark.parametrize("user", [{"id":True},{"id":0},{"id":1,"email":"not an email"}])
def test_invalid_identity_fails_closed(user):
    client,sent,issued=client_for(user)
    response=client.post("/auth/email/resend")
    assert response.status_code==401
    assert response.headers["cache-control"]=="no-store"
    assert not sent and not issued


@pytest.mark.parametrize("allowed,status", [(False,429),(1,429),(RuntimeError("secret"),503)])
def test_rate_limiter_failure(allowed,status):
    client,sent,issued=client_for({"id":1},allowed=allowed)
    response=client.post("/auth/email/resend")
    assert response.status_code==status and "secret" not in response.text
    assert response.headers["cache-control"]=="no-store"
    assert not sent and not issued


def test_stale_email_does_not_issue_token():
    client,sent,issued=client_for({"id":1,"email":"old@example.org"})
    assert client.post("/auth/email/resend").status_code==202
    assert not sent and not issued


def test_delivery_failure_is_private():
    def fail(*args):raise RuntimeError("secret-token")
    client,_,_=client_for({"id":1},deliver=fail)
    response=client.post("/auth/email/resend")
    assert response.status_code==503 and "secret-token" not in response.text
    assert response.headers["cache-control"]=="no-store"


def test_success_and_verified_account_are_indistinguishable():
    client,sent,issued=client_for({"id":1})
    response=client.post("/auth/email/resend")
    assert response.status_code==202 and response.json()=={"accepted":True}
    assert response.headers["vary"]=="Authorization, Cookie"
    assert sent==[("actual@example.org","token")] and issued==[(1,"actual@example.org")]
    client,sent,issued=client_for({"id":1},verified=True)
    assert client.post("/auth/email/resend").json()==response.json()
    assert not sent and not issued
