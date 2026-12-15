import pytest
from pyweb.security import Signer

@pytest.mark.parametrize("ttl",[True,0,-1,365*86400+1,1.5])
def test_invalid_signing_lifetime(ttl):
    with pytest.raises(ValueError,match="Invalid signing lifetime"):
        Signer(b"x"*32).sign("value",ttl)

def test_sign_and_verify():
    signer=Signer(b"x"*32)
    assert signer.verify(signer.sign({"id":1}))=={"id":1}

def test_wrong_key_type():
    with pytest.raises(ValueError):
        Signer("x"*32)
