def copy_bounded(storage,source,destination,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    with storage.open_read(source) as stream:
        return storage.put_stream(destination,iter(lambda:stream.read(65536),b""),max_bytes=max_bytes)

def validate_copy_budget(max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    return max_bytes

def validate_copy_paths(storage,source,destination):
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    return source,destination

def source_size(storage,source):
    with storage.open_read(source) as stream:
        stream.seek(0,2)
        return stream.tell()

def copy_plan(storage,source,destination,*,max_bytes):
    validate_copy_budget(max_bytes);validate_copy_paths(storage,source,destination)
    size=source_size(storage,source)
    return {"source":source,"destination":destination,"bytes":size,"fits":size<=max_bytes}

def checked_chunks(stream,*,max_bytes,chunk_size=65536):
    validate_copy_budget(max_bytes)
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
    total=0
    while True:
        data=stream.read(min(chunk_size,max_bytes-total+1))
        if not isinstance(data,bytes):raise TypeError("Expected bytes")
        if not data:return
        total+=len(data)
        if total>max_bytes:raise ValueError("Copy exceeds budget")
        yield data

def copy_checked(storage,source,destination,*,max_bytes):
    validate_copy_budget(max_bytes);validate_copy_paths(storage,source,destination)
    with storage.open_read(source) as stream:
        return storage.put_stream(destination,checked_chunks(stream,max_bytes=max_bytes),max_bytes=max_bytes)

def copy_with_manifest(storage,source,destination,*,max_bytes):
    import hashlib
    validate_copy_budget(max_bytes);validate_copy_paths(storage,source,destination)
    digest=hashlib.sha256();size=0
    with storage.open_read(source) as stream:
        def chunks():
            nonlocal size
            for data in checked_chunks(stream,max_bytes=max_bytes):
                digest.update(data);size+=len(data);yield data
        result=storage.put_stream(destination,chunks(),max_bytes=max_bytes)
    return {"result":result,"bytes":size,"sha256":digest.hexdigest()}

def copy_expected(storage,source,destination,*,expected,max_bytes):
    import hashlib,hmac
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid digest")
    validate_copy_paths(storage,source,destination);validate_copy_budget(max_bytes)
    with storage.open_read(source) as stream:
        data=b"".join(checked_chunks(stream,max_bytes=max_bytes))
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Digest mismatch")
    return storage.put_stream(destination,[data],max_bytes=max_bytes)

def compare_objects(storage,left,right,*,max_bytes):
    import hashlib
    def manifest(name):
        digest=hashlib.sha256();size=0
        with storage.open_read(name) as stream:
            for chunk in checked_chunks(stream,max_bytes=max_bytes):
                digest.update(chunk);size+=len(chunk)
        return size,digest.digest()
    return manifest(left)==manifest(right)

def copy_verified(storage,source,destination,*,max_bytes):
    report=copy_with_manifest(storage,source,destination,max_bytes=max_bytes)
    import hashlib
    digest=hashlib.sha256();size=0
    with storage.open_read(destination) as stream:
        for chunk in checked_chunks(stream,max_bytes=max_bytes):digest.update(chunk);size+=len(chunk)
    if (size,digest.hexdigest())!=(report["bytes"],report["sha256"]):raise IOError("Copied object mismatch")
    return report

