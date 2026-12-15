import pytest
from pyweb.security import Signer

def test_signer_rejects_malformed_envelopes():
    s=Signer(b"x"*32)
    assert s.verify(s.sign({"id":7}))=={"id":7}
    for token in ("x","a."+("g"*64),"a."+("0"*63),"a"*1048577):
        with pytest.raises(ValueError):s.verify(token)
    with pytest.raises(ValueError):s.sign("x"*1048576)
