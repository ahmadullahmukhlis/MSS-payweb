import pytest
from pyweb.security import Signer

@pytest.mark.parametrize("token",[None,123,b"token",[],{}])
def test_non_string_token(token):
    with pytest.raises(ValueError,match="Invalid or expired signature"):
        Signer(b"x"*32).verify(token)

def test_nonfinite_payload_rejected():
    with pytest.raises(ValueError):
        Signer(b"x"*32).sign(float("nan"))

def test_valid_signature_still_works():
    signer=Signer(b"x"*32)
    assert signer.verify(signer.sign("hello"))=="hello"
