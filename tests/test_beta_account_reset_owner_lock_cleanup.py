from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.accounts import Accounts


@pytest.mark.parametrize("locked,account",[(0,None),(1,None),(1,SimpleNamespace(email="ada@example.org",id=7))])
def test_account_issuance_closes_owner_lock_before_reads(locked,account):
    class Result:
        closed=False
        rowcount=locked
        def close(self):self.closed=True
    class Session:
        def execute(self,statement):
            self.result=Result()
            return self.result
        def scalar(self,statement):
            assert self.result.closed
            return account
        def get(self,model,identity):
            assert self.result.closed
            return account
    class DB:
        @contextmanager
        def transaction(self):
            session=Session()
            try:yield session
            finally:assert session.result.closed
    owner=SimpleNamespace(db=DB(),_issue_locked=lambda s,a,p,t:(a.email,"token"))
    expected=None if account is None else (account.email,"token")
    assert Accounts.issue_reset_for_email(owner,"ada@example.org")==expected
    if account is None:
        with pytest.raises(ValueError,match="Unknown account"):
            Accounts.issue(owner,7,"reset-password")
    else:
        assert Accounts.issue(owner,7,"reset-password")=="token"
