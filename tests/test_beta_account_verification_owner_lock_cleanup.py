from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.accounts import Accounts
from pyweb.auth import User


@pytest.mark.parametrize("locked,account,expected",[
    (0,None,None),(1,None,None),(1,SimpleNamespace(email="other@example.org"),None)
])
def test_verification_closes_lock_and_handles_missing_or_changed_owner(locked,account,expected):
    class Result:
        closed=False
        rowcount=locked
        def close(self):self.closed=True
    result=Result()
    class Session:
        def execute(self,statement):return result
        def get(self,model,identity):
            assert result.closed
            assert model is User
            return account
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert result.closed
    owner=SimpleNamespace(db=DB())
    assert Accounts.issue_verification_for_user(owner,1,expected_email="Ada@example.org")==expected
