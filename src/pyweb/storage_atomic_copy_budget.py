def copy_bounded(storage,source,destination,*,max_bytes,expected_bytes=None,overwrite=True):
    if type(max_bytes) is not int or max_bytes<0 or type(overwrite) is not bool or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)):raise ValueError("Invalid copy policy")
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    with storage.open_read(source) as stream:
        def chunks():
            count=0
            while chunk:=stream.read(65536):
                if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
                count+=len(chunk)
                if count>max_bytes or (expected_bytes is not None and count>expected_bytes):raise ValueError("Copy exceeds budget")
                yield chunk
            if expected_bytes is not None and count!=expected_bytes:raise ValueError("Copy length mismatch")
        if overwrite:return storage.put_stream(destination,chunks(),max_bytes=max_bytes)
        return storage.put_stream(destination,chunks(),max_bytes=max_bytes,overwrite=False)

def validate_copy_limit(max_bytes):
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824:
        raise ValueError("Invalid copy budget")
    return max_bytes

def copy_paths(storage,source,destination):
    a,b=storage.path(source),storage.path(destination)
    if a==b:raise ValueError("Source equals destination")
    return a,b

def source_size(storage,source):
    with storage.open_read(source) as stream:
        stream.seek(0,2)
        return stream.tell()

def copy_plan(storage,source,destination,*,max_bytes):
    validate_copy_limit(max_bytes);copy_paths(storage,source,destination)
    size=source_size(storage,source)
    return {"bytes":size,"limit":max_bytes,"fits":size<=max_bytes}

def require_copy_plan(storage,source,destination,*,max_bytes):
    plan=copy_plan(storage,source,destination,max_bytes=max_bytes)
    if not plan["fits"]:raise ValueError("Copy exceeds budget")
    return plan

def copy_checked(storage,source,destination,*,max_bytes):
    require_copy_plan(storage,source,destination,max_bytes=max_bytes)
    return copy_bounded(storage,source,destination,max_bytes=max_bytes)

def copy_authorized(storage,source,destination,*,actor,authorize,max_bytes):
    if actor is None or not callable(authorize) or authorize(actor,source,destination) is not True:
        raise PermissionError("Copy denied")
    return copy_checked(storage,source,destination,max_bytes=max_bytes)

def copy_batch_plan(storage,pairs,*,max_bytes,max_total):
    validate_copy_limit(max_total)
    if not isinstance(pairs,(list,tuple)) or not 1<=len(pairs)<=100:raise ValueError("Invalid batch")
    paths=[copy_paths(storage,a,b) for a,b in pairs]
    if len({b for a,b in paths})!=len(paths) or {a for a,b in paths}&{b for a,b in paths}:raise ValueError("Conflicting copy paths")
    plans=tuple(require_copy_plan(storage,a,b,max_bytes=max_bytes) for a,b in pairs)
    if sum(p["bytes"] for p in plans)>max_total:raise ValueError("Batch exceeds budget")
    return plans

def copy_batch_report(storage,pairs,**limits):
    plans=copy_batch_plan(storage,pairs,**limits)
    return {"count":len(plans),"bytes":sum(p["bytes"] for p in plans),"plans":plans}

def copy_digest(storage,source,destination,*,max_bytes,expected):
    from .storage_upload_digest_validation import put_verified
    require_copy_plan(storage,source,destination,max_bytes=max_bytes)
    with storage.open_read(source) as stream:
        return put_verified(storage,destination,iter(lambda:stream.read(65536),b""),expected,max_bytes=max_bytes)

def validate_copy_budget(max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    return max_bytes

def validate_copy_paths(storage,source,destination):
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    return source,destination

def copy_path_plan(storage,source,destination,*,max_bytes):
    validate_copy_budget(max_bytes);validate_copy_paths(storage,source,destination)
    size=source_size(storage,source)
    return {"source":source,"destination":destination,"bytes":size,"fits":size<=max_bytes}

def checked_chunks(stream,*,max_bytes,chunk_size=65536):
    validate_copy_budget(max_bytes)
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
    total=0
    while True:
        requested=min(chunk_size,max_bytes-total+1)
        data=stream.read(requested)
        if not isinstance(data,bytes) or len(data)>requested:raise TypeError("Expected bytes")
        if not data:return
        total+=len(data)
        if total>max_bytes:raise ValueError("Copy exceeds budget")
        yield data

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
    return copy_digest(storage,source,destination,max_bytes=max_bytes,expected=expected)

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

