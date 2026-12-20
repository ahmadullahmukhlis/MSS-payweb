from itertools import repeat
import pytest
from pyweb.http_content_encoding_policy import content_encodings

def test_encoding_policy():
    assert content_encodings("GZip, br")==("gzip","br")
    with pytest.raises(ValueError):content_encodings("gzip",supported=repeat("gzip"))
    with pytest.raises(ValueError):content_encodings(",".join(["gzip"]*17))
