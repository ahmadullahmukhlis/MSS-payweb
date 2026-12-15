from pyweb.security import Encryption

def test_encryption_token_validity():
    cipher=Encryption([Encryption.key()])
    token=cipher.encrypt_text("secret")
    assert cipher.is_valid(token)
    assert not cipher.is_valid("bad")
    assert not cipher.is_valid(None)
    assert not Encryption([Encryption.key()]).is_valid(token)
