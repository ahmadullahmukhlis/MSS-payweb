import io,hashlib,pytest
from pyweb.filesystem_stream_digest import digest_stream
def test_digest():
    assert digest_stream(io.BytesIO(b"")).size==0
    assert digest_stream(io.BytesIO(b"abc"),chunk_size=1).sha256==hashlib.sha256(b"abc").hexdigest()
    assert digest_stream(io.BytesIO(b"abc"),maximum=3).size==3
    with pytest.raises(ValueError): digest_stream(io.BytesIO(b"abc"),maximum=2)
    with pytest.raises(TypeError): digest_stream(io.StringIO("abc"))
