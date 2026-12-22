import pytest
from contextlib import nullcontext
from pyweb.auth_session_revocation_all import *
class DB:
    def transaction(self):return nullcontext(self)
    def scalar(self,stmt):return 2
def test_id():
    with pytest.raises(ValueError):revocation_user_id(True)
def test_counts():assert revocation_counts(DB(),1)=={"tokens":2,"sessions":2}
def test_auth():
    with pytest.raises(PermissionError):revocation_authorize(None,1,lambda *_:True)
def test_preview():assert revocation_preview(DB(),1,actor=1,authorize=lambda *_:True)["user_id"]==1
def test_apply(monkeypatch):
    import pyweb.auth_session_revocation_all as m
    monkeypatch.setattr(m,"revoke_all",lambda s,u:{"tokens":1,"sessions":2})
    assert revocation_apply(DB(),1,actor=1,authorize=lambda *_:True,confirmed=True)["tokens"]==1
def test_self_policy():assert not revocation_self_policy({"id":True},1)
def test_self_preview():assert revocation_self_preview(DB(),{"id":1})["sessions"]==2
def test_self_apply():
    with pytest.raises(PermissionError):revocation_self_apply(DB(),{"id":1},confirm=True,reverify=lambda _:False)
def test_router():
    from types import SimpleNamespace as N
    assert len(revocation_self_router(N(db=DB(),current_user=lambda:{"id":1}),lambda _:False).routes)==2
def test_total():assert revocation_result_total({"tokens":1,"sessions":2})==3
