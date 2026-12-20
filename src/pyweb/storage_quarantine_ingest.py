import hashlib
import hmac
import tempfile
from pathlib import Path

def ingest(stream,storage,key,scan,*,max_bytes=10485760,expected_sha256=None):
    if type(max_bytes) is not int or not 1<=max_bytes<=1073741824 or not callable(scan):raise ValueError("Invalid ingest policy")
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdefABCDEF" for c in expected_sha256)):raise ValueError("Invalid expected digest")
    digest=hashlib.sha256()
    size=0
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/"upload"
        with path.open("wb") as target:
            while True:
                chunk=stream.read(65536)
                if not isinstance(chunk,bytes):raise TypeError("Binary upload required")
                if not chunk:break
                size+=len(chunk)
                if size>max_bytes:raise ValueError("Upload too large")
                digest.update(chunk)
                target.write(chunk)
        if expected_sha256 is not None and not hmac.compare_digest(digest.hexdigest(),expected_sha256.lower()):raise ValueError("Upload digest mismatch")
        if scan(path) is not True:raise PermissionError("Upload rejected")
        if path.is_symlink() or not path.is_file():raise ValueError("Upload replaced during scan")
        with path.open("rb") as source:data=source.read(size+1)
        if len(data)!=size or not hmac.compare_digest(hashlib.sha256(data).digest(),digest.digest()):raise ValueError("Upload modified during scan")
        storage.put(key,data)
    return {"bytes":size,"sha256":digest.hexdigest()}
