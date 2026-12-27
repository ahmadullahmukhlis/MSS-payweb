import pytest
from pyweb.security import Encryption

@pytest.mark.parametrize("keys",[None,[],[None],"not a ring"])
def test_invalid_keys(keys):
    with pytest.raises(ValueError): Encryption(keys)

def test_input_validation_and_roundtrip():
    encryption=Encryption([Encryption.key()])
    token=encryption.encrypt(b"data")
    assert encryption.decrypt(token)==b"data"
    with pytest.raises(TypeError): encryption.encrypt("data")
    with pytest.raises(TypeError): encryption.decrypt(None)
    with pytest.raises(TypeError): encryption.rotate(None)
    with pytest.raises(ValueError): encryption.decrypt(token,ttl=True)
    with pytest.raises(ValueError): encryption.decrypt(token,ttl=-1)
