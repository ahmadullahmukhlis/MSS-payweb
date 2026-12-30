import pytest
from pyweb.security import Signer


def test_signing_batch_checks_lifetime_before_serialization():
    signer=Signer(b"x"*32)
    for ttl in (0,True,-1,1.5,365*86400+1):
        with pytest.raises(ValueError,match="Invalid signing lifetime"):
            signer.sign_many([],ttl=ttl)
        with pytest.raises(ValueError,match="Invalid signing lifetime"):
            signer.sign_many_for("test",[object()],ttl=ttl)
    assert signer.sign_many([],ttl=60)==()
    assert signer.verify_many(signer.sign_many([1,2],ttl=60))==(1,2)
    assert signer.verify_many_for("test",signer.sign_many_for("test",[1,2],ttl=60))==(1,2)
