import hashlib
import tempfile
from pathlib import Path

def ingest(stream,storage,key,scan,*,max_bytes=10485760):
    if type(max_bytes) is not int or not 1<=max_bytes<=1073741824: raise ValueError("Invalid size limit")
    digest=hashlib.sha256()
    size=0
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/"upload"
        with path.open("wb") as target:
            while True:
                chunk=stream.read(65536)
                if not chunk: break
                if not isinstance(chunk,bytes): raise TypeError("Binary upload required")
                size+=len(chunk)
                if size>max_bytes: raise ValueError("Upload too large")
                digest.update(chunk)
                target.write(chunk)
        if scan(path) is not True: raise PermissionError("Upload rejected")
        data=path.read_bytes()
        if hashlib.sha256(data).digest()!=digest.digest(): raise ValueError("Upload modified during scan")
        storage.put(key,data)
    return {"bytes":size,"sha256":digest.hexdigest()}
