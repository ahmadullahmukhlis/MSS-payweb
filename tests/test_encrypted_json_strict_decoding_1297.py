import pytest
from pyweb.security import Encryption

def test_decrypted_json_unicode():
    cipher=Encryption([Encryption.key()])
    for data in (br'{"name":"\ud800"}',br'{"\udfff":1}'):
        with pytest.raises(ValueError):cipher.decrypt_json(cipher.encrypt(data))
    assert cipher.decrypt_json(cipher.encrypt(br'["\ud83d\ude00"]'))==["😀"]
