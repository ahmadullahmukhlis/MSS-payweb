import pytest
from pyweb.auth_password_confirmation_pair import password_reset_checked

def test_reset_fields():
    calls=[]
    def hash_password(value):calls.append("hash");return "encoded"
    def consume(token,encoded):calls.append("consume");return True
    data={"password":"valid password 123","password_confirmation":"valid password 123","token":"opaque"}
    with pytest.raises(ValueError):password_reset_checked(data,consume,hash_password,token_field="password")
    with pytest.raises(ValueError):password_reset_checked(data,consume,hash_password,confirmation_field="token")
    assert not calls
    assert password_reset_checked(data,consume,hash_password)
    assert calls==["hash","consume"]
