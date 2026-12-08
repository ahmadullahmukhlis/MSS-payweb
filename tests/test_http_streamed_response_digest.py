import hashlib
import pytest
from pyweb.http_streamed_response_digest import verify_download

def test_download():
    chunks=[]
    expected=hashlib.sha256(b"abcd").hexdigest()
    assert verify_download([b"ab",b"cd"],expected,chunks.append)==4
    assert chunks==[b"ab",b"cd"]
    with pytest.raises(ValueError):verify_download([b"abc"],expected,lambda _:None)
    with pytest.raises(ValueError):verify_download([b"abcd"],expected,lambda _:None,max_bytes=3)
