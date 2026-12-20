import hashlib
from dataclasses import dataclass
@dataclass(frozen=True)
class StreamDigest:
    size:int
    sha256:str
def digest_stream(stream,*,maximum=10485760,chunk_size=65536):
    if type(maximum) is not int or maximum<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError("Invalid limits")
    digest=hashlib.sha256()
    size=0
    while True:
        chunk=stream.read(min(chunk_size,maximum-size+1))
        if not isinstance(chunk,bytes): raise TypeError("Expected binary stream")
        if not chunk: break
        size+=len(chunk)
        if size>maximum: raise ValueError("Stream exceeds limit")
        digest.update(chunk)
    return StreamDigest(size,digest.hexdigest())


def verify_stream(stream,expected_sha256,*,expected_size=None,maximum=10485760,chunk_size=65536):
    import re,hmac
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",expected_sha256):raise ValueError("Invalid digest")
    if expected_size is not None and (type(expected_size) is not int or expected_size<0):raise ValueError("Invalid expected size")
    result=digest_stream(stream,maximum=maximum,chunk_size=chunk_size)
    return hmac.compare_digest(result.sha256,expected_sha256.lower()) and (expected_size is None or result.size==expected_size)
