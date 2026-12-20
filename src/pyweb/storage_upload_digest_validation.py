import hashlib,hmac

def put_verified(storage,name,chunks,expected_sha256,*,max_bytes,expected_bytes=None,overwrite=True):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0 or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)) or type(overwrite) is not bool:raise ValueError("Invalid upload policy")
    digest=hashlib.sha256()
    def verified():
        size=0
        for chunk in chunks:
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            size+=len(chunk)
            if size>max_bytes or (expected_bytes is not None and size>expected_bytes):raise ValueError("Upload exceeds budget")
            digest.update(chunk)
            yield chunk
        if expected_bytes is not None and size!=expected_bytes:raise ValueError("Upload length mismatch")
        if not hmac.compare_digest(digest.hexdigest(),expected_sha256):raise ValueError("Checksum mismatch")
    if overwrite:return storage.put_stream(name,verified(),max_bytes=max_bytes)
    return storage.put_stream(name,verified(),max_bytes=max_bytes,overwrite=False)

def validate_digest(value):
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):raise ValueError("Invalid SHA-256")
    return value

def validate_upload_limits(max_bytes,max_chunks):
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:raise ValueError("Invalid upload budget")
    return max_bytes,max_chunks

def bounded_chunks(chunks,*,max_bytes,max_chunks=10000):
    validate_upload_limits(max_bytes,max_chunks);size=0
    for count,chunk in enumerate(chunks,1):
        if count>max_chunks:raise ValueError("Too many chunks")
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        size+=len(chunk)
        if size>max_bytes:raise ValueError("Upload too large")
        if chunk:yield chunk

def chunk_manifest(chunks,**limits):
    digest=hashlib.sha256();size=0;count=0
    for chunk in bounded_chunks(chunks,**limits):
        digest.update(chunk);size+=len(chunk);count+=1
    return {"bytes":size,"chunks":count,"sha256":digest.hexdigest()}

def require_manifest_digest(manifest,expected):
    if not hmac.compare_digest(validate_digest(manifest["sha256"]),validate_digest(expected)):raise ValueError("Checksum mismatch")
    return manifest

def verified_chunks(chunks,expected,**limits):
    validate_digest(expected);digest=hashlib.sha256()
    for chunk in bounded_chunks(chunks,**limits):
        digest.update(chunk);yield chunk
    require_manifest_digest({"sha256":digest.hexdigest()},expected)

def put_checked(storage,name,chunks,expected,*,max_bytes,max_chunks=10000):
    validate_digest(expected);validate_upload_limits(max_bytes,max_chunks)
    return storage.put_stream(name,verified_chunks(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks),max_bytes=max_bytes)

def put_authorized(storage,name,chunks,expected,*,actor,authorize,**limits):
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:raise PermissionError("Upload denied")
    return put_checked(storage,name,chunks,expected,**limits)

def put_exact(storage,name,chunks,expected,*,size,max_chunks=10000):
    validate_upload_limits(size,max_chunks)
    def exact():
        actual=0
        for chunk in verified_chunks(chunks,expected,max_bytes=size,max_chunks=max_chunks):
            actual+=len(chunk);yield chunk
        if actual!=size:raise ValueError("Upload size mismatch")
    return storage.put_stream(name,exact(),max_bytes=size)

def verify_upload(chunks,expected,**limits):
    return require_manifest_digest(chunk_manifest(chunks,**limits),expected)
