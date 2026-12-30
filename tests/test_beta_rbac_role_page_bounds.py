from contextlib import contextmanager
import pytest
from pyweb.authorization import Authorization


def test_invalid_role_pages_and_selection_precede_database_access():
    access=Authorization(object())
    for after in (True,-1,2**63):
        with pytest.raises(ValueError,match="Invalid page"):
            access.role_user_ids("member",after=after)
    for helper in (access.has_all_roles,access.has_any_role):
        with pytest.raises(ValueError,match="Roles required"):
            helper(1,*["member"]*101)


@pytest.mark.parametrize("broken",[False,True])
def test_role_membership_page_closes_result(broken):
    class Result:
        closed=False
        def __iter__(self):
            yield 1
            if broken:raise RuntimeError("read failed")
        def close(self):self.closed=True
    result=Result()
    class Session:
        def scalars(self,stmt):return result
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert result.closed
    access=Authorization(DB())
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):access.role_user_ids("member")
    else:assert access.role_user_ids("member")== (1,)
