import pytest
from pyweb.security import Encryption

def test_decrypted_json_rejects_ambiguous_data():
    cipher=Encryption([Encryption.key()])
    assert cipher.decrypt_json(cipher.encrypt_json({"x":1}))=={"x":1}
    for data in (b'{"x":1,"x":2}',b'{"x":NaN}'):
        with pytest.raises(ValueError):cipher.decrypt_json(cipher.encrypt(data))
