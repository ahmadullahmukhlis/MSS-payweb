import pytest
from pyweb.security import Encryption

def test_encrypt_json_unicode_guard():
    cipher=Encryption([Encryption.key()])
    assert cipher.decrypt_json(cipher.encrypt_json({"name":"سلام"}))=={"name":"سلام"}
    with pytest.raises(ValueError):cipher.encrypt_json({"name":chr(0xd800)})
