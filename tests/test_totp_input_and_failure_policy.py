import pytest
from pyweb.accounts import Accounts

def test_totp_validation():
    secret=Accounts.new_secret()
    assert len(Accounts.code(secret,1))==6
    for value in [None,"bad","A"*31]:
        with pytest.raises(ValueError): Accounts.code(value,1)
    for step in [True,-1,2**64]:
        with pytest.raises(ValueError): Accounts.code(secret,step)
    account=Accounts(None)
    for now in [float("nan"),-1,True,float("inf")]:
        assert account.matching_step(secret,"123456",now) is None
    with pytest.raises(ValueError): account.enable_mfa(True,secret,"123456")
