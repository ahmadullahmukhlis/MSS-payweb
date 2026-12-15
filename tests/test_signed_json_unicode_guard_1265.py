import pytest
from pyweb.security import Signer

def test_signer_rejects_invalid_unicode():
    signer=Signer(b"x"*32)
    assert signer.verify(signer.sign({"name":"سلام"}))=={"name":"سلام"}
    with pytest.raises(ValueError):signer.sign({"name":chr(0xd800)})
    with pytest.raises(ValueError):signer.sign({chr(0xdfff):1})
