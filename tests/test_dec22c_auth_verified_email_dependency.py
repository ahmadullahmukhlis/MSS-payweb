import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
import pyweb.auth_verified_email_dependency as m
class S:
    def execute(self,*a):return N(all=lambda:[(1,1)])
A=N(db=N(transaction=lambda:nullcontext(S())))
def test_ids():assert m.verification_identity_batch([1,2])==(1,2)
def test_batch():assert m.verification_status_batch(A,[1,2])=={1:True,2:False}
def test_auth():
    with pytest.raises(PermissionError):m.verification_batch_authorized(A,[1],actor=None,authorize=lambda *_:True)
def test_report():assert m.verification_batch_report({1:True,2:False})["verified"]==(1,)
def test_require():
    with pytest.raises(PermissionError):m.verification_batch_require({1:False})
def test_changes():assert m.verification_batch_changes({1:False},{1:True})["verified"]==(1,)
def test_response():assert m.verification_batch_response(A,[1],actor=1,authorize=lambda *_:True).status_code==200
def test_target(monkeypatch):
    monkeypatch.setattr(m,"verification_require",lambda a,u:u)
    assert m.verification_require_target(A,1,2,lambda *_:True)==1
def test_handler(monkeypatch):
    monkeypatch.setattr(m,"verification_require",lambda a,u:u)
    assert m.verification_target_handler(A,lambda u,t:t,lambda *_:True)(1,2)==2
def test_service():assert m.verification_batch_service(A,lambda *_:True)(1,[1])=={1:True}
