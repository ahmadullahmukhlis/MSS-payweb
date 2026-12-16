import base64,hashlib,hmac
import pytest
from pyweb.security import Signer

def test_deep_signed_json_has_normalized_error():
    key=b"x"*32
    raw=base64.urlsafe_b64encode(b"["*2000+b"0"+b"]"*2000).decode()
    token=raw+"."+hmac.new(key,raw.encode(),hashlib.sha256).hexdigest()
    with pytest.raises(ValueError,match="Invalid or expired"):Signer(key).verify(token)
