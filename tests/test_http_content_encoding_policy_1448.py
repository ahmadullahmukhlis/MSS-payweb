import pytest
from pyweb.http_content_encoding_policy import content_encodings
def test_encoding():
    assert content_encodings("")==()
    assert content_encodings("GZIP, br")==("gzip","br")
    assert content_encodings("identity")==("identity",)
    with pytest.raises(ValueError): content_encodings("unknown")
    with pytest.raises(ValueError): content_encodings("identity,gzip")
