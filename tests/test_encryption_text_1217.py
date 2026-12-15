import pytest
from pyweb.security import Encryption

def test_encrypted_text_roundtrip():
    cipher=Encryption([Encryption.key()])
    assert cipher.decrypt_text(cipher.encrypt_text("سلام"))=="سلام"
    with pytest.raises(TypeError):cipher.encrypt_text(b"data")
    with pytest.raises(UnicodeDecodeError):cipher.decrypt_text(cipher.encrypt(bytes([255])))
