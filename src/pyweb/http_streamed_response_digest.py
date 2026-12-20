import hashlib
import hmac
from tempfile import SpooledTemporaryFile

def verify_download(chunks,expected,write,*,max_bytes=104857600,max_chunks=100000,verify_before_write=False):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256 digest")
    if not callable(write) or type(max_bytes) is not int or max_bytes<1 or type(max_chunks) is not int or not 1<=max_chunks<=1000000 or type(verify_before_write) is not bool:raise ValueError("Invalid download configuration")
    digest=hashlib.sha256()
    total=0
    def consume(sink):
        nonlocal total
        for count,chunk in enumerate(chunks,1):
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            total+=len(chunk)
            if total>max_bytes or count>max_chunks:raise ValueError("Download exceeds limit")
            digest.update(chunk)
            sink(chunk)
        if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError("Download integrity failure")
    if verify_before_write:
        with SpooledTemporaryFile(max_size=1048576,mode="w+b") as stage:
            consume(stage.write)
            stage.seek(0)
            for chunk in iter(lambda:stage.read(65536),b""):write(chunk)
    else:consume(write)
    return total
