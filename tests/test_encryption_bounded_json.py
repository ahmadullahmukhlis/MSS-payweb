import pytest
from pyweb.security import Encryption
def test_bounded_json():
    e=Encryption([Encryption.key()])
    token=e.encrypt_json_bounded({"a":"é"})
    assert e.decrypt_json_bounded(token)=={"a":"é"}
    with pytest.raises(ValueError):e.decrypt_json_bounded(token,maximum_bytes=2)
    with pytest.raises(ValueError):e.decrypt_json_bounded(e.encrypt(b'{"a":1,"a":2}'))
