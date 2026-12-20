import hashlib
import hmac
import re

def transfer(source,destination,name,target,*,expected_sha256,max_bytes,expected_size=None,overwrite=True):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0 or type(overwrite) is not bool or (expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes)):raise ValueError("Invalid transfer policy")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            total=0
            while True:
                data=stream.read(65536)
                if not isinstance(data,bytes):raise TypeError("Expected binary stream")
                if not data:break
                total+=len(data)
                if total>max_bytes or (expected_size is not None and total>expected_size):raise ValueError("Transfer size mismatch")
                digest.update(data)
                yield data
            if expected_size is not None and total!=expected_size:raise ValueError("Transfer size mismatch")
            if not hmac.compare_digest(digest.hexdigest(),expected_sha256.lower()):raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes,overwrite=overwrite)
