from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.accounts import Accounts


def test_password_reset_closes_each_revocation_before_next_operation(monkeypatch):
    import pyweb.account_token_revocation as revocation
    import argon2
    results=[]
    account=SimpleNamespace(password_hash="old")
    class Result:
        closed=False
        def close(self):self.closed=True
    class Session:
        def get(self,*args):return account
        def execute(self,statement):
            assert all(r.closed for r in results)
            result=Result()
            results.append(result)
            return result
    class DB:
        @contextmanager
        def transaction(self):
            yield Session()
            assert all(r.closed for r in results)
    def revoke(session,uid):
        assert uid==1
        assert len(results)==3 and all(r.closed for r in results)
    monkeypatch.setattr(revocation,"revoke_personal_tokens",revoke)
    monkeypatch.setattr(argon2,"PasswordHasher",lambda:SimpleNamespace(hash=lambda password:"new"))
    owner=SimpleNamespace(db=DB(),validate_new_password=lambda p:None,consume=lambda s,r,p:1)
    Accounts.reset_password(owner,"token","new password")
    assert account.password_hash=="new"
    assert len(results)==3
