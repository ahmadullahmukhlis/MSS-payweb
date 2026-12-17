import hashlib,hmac

def put_verified(storage,name,chunks,expected_sha256,*,max_bytes):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    digest=hashlib.sha256()
    def verified():
        for chunk in chunks:
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            digest.update(chunk)
            yield chunk
        if not hmac.compare_digest(digest.hexdigest(),expected_sha256):raise ValueError("Checksum mismatch")
    return storage.put_stream(name,verified(),max_bytes=max_bytes)

def validate_sha256(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid digest")
    return expected

def validate_limits(max_bytes,max_chunks):
    if type(max_bytes) is not int or max_bytes<0 or type(max_chunks) is not int or max_chunks<1:raise ValueError("Invalid upload limits")
    return max_bytes,max_chunks

def bounded_upload(chunks,*,max_bytes,max_chunks=100000):
    validate_limits(max_bytes,max_chunks);size=0
    for i,chunk in enumerate(chunks):
        if i>=max_chunks:raise ValueError("Upload chunk budget exceeded")
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        size+=len(chunk)
        if size>max_bytes:raise ValueError("Upload byte budget exceeded")
        yield chunk

def upload_manifest(chunks,*,max_bytes,max_chunks=100000):
    digest=hashlib.sha256();size=count=0
    for chunk in bounded_upload(chunks,max_bytes=max_bytes,max_chunks=max_chunks):
        size+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":size,"chunks":count,"sha256":digest.hexdigest()}

def verify_manifest(manifest,expected,*,expected_size=None):
    validate_sha256(expected)
    if expected_size is not None and (type(expected_size) is not int or expected_size<0):raise ValueError("Invalid expected size")
    return hmac.compare_digest(validate_sha256(manifest["sha256"]),expected) and (expected_size is None or manifest["bytes"]==expected_size)

def verified_upload_chunks(chunks,expected,*,max_bytes,max_chunks=100000,expected_size=None):
    validate_sha256(expected);validate_limits(max_bytes,max_chunks)
    if expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes):raise ValueError("Invalid size")
    digest=hashlib.sha256();size=0
    for chunk in bounded_upload(chunks,max_bytes=max_bytes,max_chunks=max_chunks):
        size+=len(chunk);digest.update(chunk);yield chunk
    if not verify_manifest({"sha256":digest.hexdigest(),"bytes":size},expected,expected_size=expected_size):raise ValueError("Upload integrity mismatch")

def put_checked(storage,name,chunks,expected,*,max_bytes,max_chunks=100000,expected_size=None):
    validate_sha256(expected);validate_limits(max_bytes,max_chunks)
    return storage.put_stream(name,verified_upload_chunks(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks,expected_size=expected_size),max_bytes=max_bytes)

def buffer_verified_upload(chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    return b"".join(verified_upload_chunks(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks))

def put_buffered(storage,name,chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    data=buffer_verified_upload(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    return storage.put_stream(name,[data],max_bytes=max_bytes)

def put_with_report(storage,name,chunks,expected,*,max_bytes,max_chunks=100000,expected_size=None):
    size=count=0
    def observed():
        nonlocal size,count
        for chunk in verified_upload_chunks(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks,expected_size=expected_size):
            size+=len(chunk);count+=1;yield chunk
    result=storage.put_stream(name,observed(),max_bytes=max_bytes)
    return {"result":result,"bytes":size,"chunks":count,"sha256":expected}

