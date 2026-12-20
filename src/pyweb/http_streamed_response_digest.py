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

def validate_digest(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    return expected

def validate_budget(max_bytes,max_chunks):
    if type(max_bytes) is not int or max_bytes<0 or type(max_chunks) is not int or max_chunks<1:raise ValueError("Invalid stream budget")
    return max_bytes,max_chunks

def bounded_download(chunks,*,max_bytes,max_chunks=100000):
    validate_budget(max_bytes,max_chunks);total=0
    for i,chunk in enumerate(chunks):
        if i>=max_chunks:raise ValueError("Chunk budget exceeded")
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        total+=len(chunk)
        if total>max_bytes:raise ValueError("Byte budget exceeded")
        yield chunk

def download_manifest(chunks,*,max_bytes=104857600,max_chunks=100000):
    digest=hashlib.sha256();total=count=0
    for chunk in bounded_download(chunks,max_bytes=max_bytes,max_chunks=max_chunks):
        total+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":total,"chunks":count,"sha256":digest.hexdigest()}

def require_manifest_digest(manifest,expected):
    if not hmac.compare_digest(validate_digest(manifest["sha256"]),validate_digest(expected)):raise ValueError("Download integrity failure")
    return manifest

def verified_bytes(chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    validate_digest(expected)
    data=b"".join(bounded_download(chunks,max_bytes=max_bytes,max_chunks=max_chunks))
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Download integrity failure")
    return data

def verified_write(chunks,expected,write,*,max_bytes=1048576,max_chunks=100000):
    if not callable(write):raise TypeError("Writer required")
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    write(data)
    return len(data)

def verify_expected_size(chunks,expected,*,size,max_bytes=1048576,max_chunks=100000):
    if type(size) is not int or not 0<=size<=max_bytes:raise ValueError("Invalid size")
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    if len(data)!=size:raise ValueError("Download size mismatch")
    return data

def download_to_storage(storage,name,chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    return storage.put(name,data)

def verify_download_report(chunks,expected,*,max_bytes=104857600,max_chunks=100000):
    validate_digest(expected)
    return require_manifest_digest(download_manifest(chunks,max_bytes=max_bytes,max_chunks=max_chunks),expected)

