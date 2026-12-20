from io import BytesIO
from hashlib import sha256
from pyweb.filesystem_stream_digest import verify_stream

def test_digest_verification():
    digest=sha256(b"abc").hexdigest()
    assert verify_stream(BytesIO(b"abc"),digest,expected_size=3)
    assert not verify_stream(BytesIO(b"abc"),digest,expected_size=4)
    assert not verify_stream(BytesIO(b"xyz"),digest)
