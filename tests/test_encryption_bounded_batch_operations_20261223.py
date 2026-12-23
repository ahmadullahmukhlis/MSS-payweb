
import pytest
from pyweb.security import Encryption

def test_batch_fields_and_rotation():
    old_key,new_key=Encryption.key(),Encryption.key()
    old=Encryption([old_key])
    combined=Encryption([new_key,old_key])
    new=Encryption([new_key])
    tokens=old.encrypt_many([b"a",b"b"])
    assert combined.decrypt_many(tokens)==(b"a",b"b")
    assert new.decrypt_many(combined.rotate_many(tokens))==(b"a",b"b")
    assert combined.validate_many([tokens[0],"invalid"])==(True,False)
    fields=old.encrypt_fields({"a":b"alpha","b":b"beta"})
    assert combined.decrypt_fields(fields)=={"a":b"alpha","b":b"beta"}
    assert new.decrypt_fields(combined.rotate_fields(fields))=={"a":b"alpha","b":b"beta"}
    assert new.decrypt(combined.reencrypt_with(tokens[0],new))==b"a"

def test_budgets():
    enc=Encryption([Encryption.key()])
    token=enc.encrypt_bounded(b"a",maximum_bytes=1)
    assert enc.decrypt_bounded(token,maximum_bytes=1)==b"a"
    with pytest.raises(ValueError):
        enc.decrypt_bounded(token,maximum_bytes=0)
    with pytest.raises(ValueError):
        enc.encrypt_bounded(b"ab",maximum_bytes=1)
    with pytest.raises(ValueError):
        enc.encrypt_many([b"a"]*101)
