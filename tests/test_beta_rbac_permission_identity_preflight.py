import pytest
from pyweb.authorization import Authorization


def test_permission_checks_reject_invalid_identities_without_database():
    access=Authorization(object())
    for uid in (True,0,-1,2**63,"1"):
        with pytest.raises(ValueError,match="Invalid user identity"):
            access.permissions(uid)
        with pytest.raises(ValueError,match="Invalid user identity"):
            access.allows(uid,"read")
    for helper in (access.allows_all,access.allows_any):
        with pytest.raises(ValueError,match="Permissions required"):
            helper(1,*["read"]*101)
