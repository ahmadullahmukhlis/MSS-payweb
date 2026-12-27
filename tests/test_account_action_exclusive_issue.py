import pytest
from pyweb.accounts import Accounts
def test_exclusive_validation():
    a=Accounts(None)
    for uid,purpose,ttl in [(True,"reset-password",30),(1,"bad",30),(1,"reset-password",True)]:
        with pytest.raises(ValueError):a.issue_exclusive(uid,purpose,ttl=ttl)
