import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
import pyweb.auth_email_verification_resend as m
class S:
    def get(self,model,uid):return N(email="a@example.com") if model is m.User else N(verified=0)
A=N(db=N(transaction=lambda:nullcontext(S())),limiter=N(allow=lambda _:True),accounts=N(issue_verification_for_user=lambda uid,expected_email=None:("a@example.com","token")),current_user=lambda:{"id":1})
def test_identity():assert m.resend_user_identity({"id":1})==1
def test_key():assert m.resend_rate_key(1)=="verification-resend:1"
def test_rate():assert m.resend_rate_require(A,1)==1
def test_account():assert not m.resend_account_status(A,1)["verified"]
def test_delivery():
    rows=[];assert m.resend_issue_delivery(A,1,lambda *v:rows.append(v))=="dispatched"
    assert rows==[("a@example.com","token")]
def test_execute():assert m.resend_execute(A,{"id":1},lambda *_:None)=="dispatched"
def test_response():assert m.resend_public_response().status_code==202
def test_policy():
    with pytest.raises(m.HTTPException):m.resend_policy_execute(A,{"id":1},lambda *_:None,lambda _:False)
def test_service():assert callable(m.resend_checked_service(A,lambda *_:None,lambda _:True))
def test_router():assert len(m.resend_checked_router(A,lambda *_:None,lambda _:True).routes)==1
