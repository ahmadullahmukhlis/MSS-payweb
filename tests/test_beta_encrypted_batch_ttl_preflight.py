import pytest
from pyweb.security import Encryption


def test_encrypted_batches_validate_ttl_even_if_empty():
    encryption=Encryption([Encryption.key()])
    for ttl in (-1,True,1.5,"60"):
        for helper in (encryption.decrypt_many,encryption.validate_many):
            with pytest.raises(ValueError,match="Invalid encryption lifetime"):
                helper([],ttl=ttl)
        with pytest.raises(ValueError,match="Invalid encryption lifetime"):
            encryption.decrypt_fields({},ttl=ttl)
    token=encryption.encrypt(b"sample")
    assert encryption.decrypt_many([token],ttl=60)==(b"sample",)
    assert encryption.validate_many([token,"invalid"],ttl=60)==(True,False)
    assert encryption.decrypt_many([],ttl=60)==()
