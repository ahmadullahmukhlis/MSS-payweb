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
