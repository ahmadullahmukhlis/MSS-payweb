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

def put_checked(storage,name,chunks,expected,*,max_bytes,max_chunks=10000,expected_size=None):
    validate_digest(expected);validate_upload_limits(max_bytes,max_chunks)
    if expected_size is not None:
        if type(expected_size) is not int or not 0<=expected_size<=max_bytes:raise ValueError("Invalid expected size")
        return put_exact(storage,name,chunks,expected,size=expected_size,max_chunks=max_chunks)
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

def validate_sha256(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid digest")
    return expected

def validate_limits(max_bytes,max_chunks):
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:raise ValueError("Invalid upload limits")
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


def upload_bytes_manifest(data,*,maximum=1048576):
    if not isinstance(data,bytes): raise TypeError('Expected bytes')
    return upload_manifest([data],max_bytes=maximum)


def upload_expected_manifest(expected,size,*,maximum=1048576):
    validate_sha256(expected);validate_limits(maximum,1)
    if type(size) is not int or not 0<=size<=maximum: raise ValueError('Invalid upload size')
    return {'sha256':expected,'bytes':size}


def upload_matches(data,expected,*,maximum=1048576):
    if not isinstance(expected,dict) or set(expected)!={'bytes','sha256'}: raise ValueError('Invalid expected manifest')
    row=upload_expected_manifest(expected['sha256'],expected['bytes'],maximum=maximum)
    return verify_manifest(upload_bytes_manifest(data,maximum=maximum),row['sha256'],expected_size=row['bytes'])


def upload_require_bytes(data,expected,*,maximum=1048576):
    if not upload_matches(data,expected,maximum=maximum): raise ValueError('Upload integrity mismatch')
    return data


def upload_stage(chunks,expected,*,maximum=1048576,max_chunks=10000):
    if not isinstance(expected,dict) or set(expected)!={'bytes','sha256'}: raise ValueError('Invalid manifest')
    row=upload_expected_manifest(expected['sha256'],expected['bytes'],maximum=maximum)
    return b''.join(verified_upload_chunks(chunks,row['sha256'],max_bytes=maximum,max_chunks=max_chunks,expected_size=row['bytes']))


def upload_authorized(storage,name,chunks,expected,*,actor,authorize,maximum=1048576):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True: raise PermissionError('Upload denied')
    data=upload_stage(chunks,expected,maximum=maximum)
    return storage.put_stream(name,[data],max_bytes=maximum,overwrite=False)


def upload_batch_stage(entries,*,maximum=1048576,max_total=16777216):
    validate_limits(max_total,100)
    if not isinstance(entries,(list,tuple)) or len(entries)>100: raise ValueError('Invalid batch')
    result={};total=0
    for name,chunks,expected in entries:
        if not isinstance(name,str) or not name or name in result: raise ValueError('Invalid name')
        data=upload_stage(chunks,expected,maximum=min(maximum,max_total-total));result[name]=data;total+=len(data)
    return result


def upload_batch_report(entries,**limits):
    rows=upload_batch_stage(entries,**limits)
    return {'objects':len(rows),'bytes':sum(map(len,rows.values())),'manifests':{k:upload_bytes_manifest(v,maximum=len(v)) for k,v in rows.items()}}


def upload_stream_chunks(stream,*,maximum=1048576,chunk_size=65536):
    validate_limits(maximum,1)
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError('Invalid chunk size')
    total=0
    while True:
        size=min(chunk_size,maximum-total+1);data=stream.read(size)
        if not isinstance(data,bytes) or len(data)>size: raise IOError('Invalid stream')
        if not data: return
        total+=len(data)
        if total>maximum: raise ValueError('Upload exceeds budget')
        yield data


def upload_stream_verified(stream,expected,*,maximum=1048576):
    return upload_stage(upload_stream_chunks(stream,maximum=maximum),expected,maximum=maximum)
