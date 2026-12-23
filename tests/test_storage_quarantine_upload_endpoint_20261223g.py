import hashlib
import pytest
from pyweb import storage_quarantine_upload_endpoint as m
def test_digest():
    assert m.verify_digest(b"x")==hashlib.sha256(b"x").hexdigest()
    with pytest.raises(ValueError):m.verify_digest(b"x","0"*64)
def test_policy():
    with pytest.raises(PermissionError):m.authorize_upload(lambda *_:False,1,"a")
    with pytest.raises(ValueError):m.upload_key("../x")
    assert m.upload_response({"key":"a"}).status_code==201
