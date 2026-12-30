from contextlib import contextmanager
import pytest
from pyweb.authorization import Authorization


@pytest.mark.parametrize("uid",[True,0,-1,2**63,10**1000,"1"])
def test_invalid_role_mutation_identity_fails_before_database(uid):
    access=Authorization(object())
    for helper in (access.assign_many,access.unassign_many):
        with pytest.raises(ValueError,match="Invalid role selection"):
            helper(uid,["member"])
    with pytest.raises(ValueError,match="Invalid user identity"):
        access.revoke_all_roles(uid)


def test_role_revocations_close_mutation_result():
    class Result:
        closed=False
        rowcount=2
        def close(self):self.closed=True
    class Session:
        def execute(self,stmt):
            self.result=Result()
            return self.result
    class DB:
        @contextmanager
        def transaction(self):
            session=Session()
            try:yield session
            finally:assert session.result.closed
    access=Authorization(DB())
    assert access.unassign_many(1,["member"])==2
    assert access.revoke_all_roles(1)==2
