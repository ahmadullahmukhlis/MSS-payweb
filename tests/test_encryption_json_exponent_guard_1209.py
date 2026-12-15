import pytest
from pyweb.security import Encryption

def test_encrypted_json_exponent_overflow():
    cipher=Encryption([Encryption.key()])
    for raw in (b'{"x":1e999}',b'{"x":-1e999}'):
        with pytest.raises(ValueError,match="Nonfinite"):cipher.decrypt_json(cipher.encrypt(raw))
    assert cipher.decrypt_json(cipher.encrypt(b'{"x":1e2}'))=={"x":100.0}
