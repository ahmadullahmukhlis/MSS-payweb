import base64,hmac,hashlib
import pytest
from pyweb.security import Signer

def test_authenticated_malformed_claims_are_rejected():
    key=b"x"*32
    signer=Signer(key)
    for payload in (b'[{"a":1,"a":2},9999999999]',b'[1e999,9999999999]',b'[NaN,9999999999]',br'["\ud800",9999999999]'):
        raw=base64.urlsafe_b64encode(payload).decode()
        mac=hmac.new(key,raw.encode(),hashlib.sha256).hexdigest()
        with pytest.raises(ValueError):signer.verify(raw+"."+mac)
    assert signer.verify(signer.sign({"name":"سلام"}))=={"name":"سلام"}
