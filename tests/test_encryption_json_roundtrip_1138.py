import pytest
from pyweb.security import Encryption
from cryptography.fernet import InvalidToken
def test_encrypted_json_roundtrip():
    e=Encryption([Encryption.key()])
    token=e.encrypt_json({"value":[None,True,42,"سلام"]})
    assert e.decrypt_json(token)=={"value":[None,True,42,"سلام"]}
    with pytest.raises(ValueError):e.encrypt_json(float("nan"))
    with pytest.raises(InvalidToken):Encryption([Encryption.key()]).decrypt_json(token)
